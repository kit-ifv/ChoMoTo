/**
 * Windows-style rubber-band selection for a container full of cells.
 *
 * installMarqueeSelection(gridId, cellAttr, eventName, fromPage)
 *   gridId    - DOM id of the container (NiceGUI: "c" + element.id)
 *   cellAttr  - attribute that marks selectable cells, e.g. "data-cell" (its value is the cell id)
 *   eventName - name of the CustomEvent dispatched on the container after a drag; detail = { ids: [...] }
 *   fromPage  - true: a drag may start anywhere on the page (the area around the table as well);
 *               false: only inside the container
 *
 * - The rectangle is anchored to the *content*, not to the screen: while the pointer is near the edge of the
 *   scrollable area (or the window) the content scrolls automatically and the rectangle grows with it, so cells
 *   that are currently out of view can be marked too.
 * - A plain click (< THRESHOLD px of movement) is left untouched, so normal clicks on checkboxes still work.
 * - Mousedowns inside elements matching IGNORE (inputs, buttons, scrollbars, elements with the class
 *   "marquee-ignore", ...) never start a selection.
 * - Calling this again for the same cellAttr/eventName (e.g. after the grid was re-rendered) replaces the
 *   previous installation instead of stacking listeners.
 */
function installMarqueeSelection(gridId, cellAttr, eventName, fromPage) {
    var THRESHOLD = 4;   // px of movement before a press turns into a drag
    var EDGE_ZONE = 40;  // px from the edge of a scroll area in which autoscroll is active
    var MAX_SPEED = 28;  // px per frame at the edge; up to twice that when the pointer is outside
    var IGNORE = '.marquee-ignore, input, textarea, select, button, a, [contenteditable="true"], ' +
        '.q-field, .q-btn, .q-menu, .q-dialog, .q-tooltip, .q-drawer, .q-header, .q-footer';
    var tries = 0;

    function init() {
        var grid = document.getElementById(gridId);
        if (!grid) {
            if (tries++ < 50) setTimeout(init, 50);
            return;
        }

        var area = fromPage ? document : grid;
        var registry = (area._marqueeInstalls = area._marqueeInstalls || {});
        var key = cellAttr + '|' + eventName;
        if (registry[key]) registry[key]();  // replace the installation of the previous (removed) grid

        var cellSelector = '[' + cellAttr + ']';
        var box = null, raf = 0, scroller = null, startedInScroller = false;
        var sgx = 0, sgy = 0;                 // press position in grid coordinates (moves with the content)
        var lastX = 0, lastY = 0;             // latest pointer position (client coordinates)
        var lastGl = 0, lastGt = 0;           // grid position at the last update (detects scrolling)
        var pressed = false, dragging = false, lastHits = [];

        // ---------- helpers ----------

        function findScroller(el) {
            var p = el.parentElement;
            while (p && p !== document.body && p !== document.documentElement) {
                var s = getComputedStyle(p);
                if (/(auto|scroll)/.test(s.overflowX + ' ' + s.overflowY) &&
                    (p.scrollHeight > p.clientHeight || p.scrollWidth > p.clientWidth)) {
                    return p;
                }
                p = p.parentElement;
            }
            return null;
        }

        // visible client area of a scroll container (without scrollbars), clipped to the viewport
        function innerRect(el) {
            var r = el.getBoundingClientRect();
            var l = r.left + el.clientLeft, t = r.top + el.clientTop;
            return {
                l: Math.max(l, 0),
                t: Math.max(t, 0),
                r: Math.min(l + el.clientWidth, document.documentElement.clientWidth),
                b: Math.min(t + el.clientHeight, window.innerHeight)
            };
        }

        function viewportRect() {
            return { l: 0, t: 0, r: document.documentElement.clientWidth, b: window.innerHeight };
        }

        function onScrollbar(e) {
            var d = document.documentElement;
            if (e.clientX >= d.clientWidth || e.clientY >= d.clientHeight) return true;  // page scrollbar
            var t = e.target, r = t.getBoundingClientRect();
            if (t.clientWidth && e.clientX > r.left + t.clientLeft + t.clientWidth) return true;
            if (t.clientHeight && e.clientY > r.top + t.clientTop + t.clientHeight) return true;
            return false;
        }

        function edgeSpeed(p, lo, hi) {
            var s = 0;
            if (p < lo + EDGE_ZONE) {
                s = -Math.min(2, (lo + EDGE_ZONE - p) / EDGE_ZONE) * MAX_SPEED;
            } else if (p > hi - EDGE_ZONE) {
                s = Math.min(2, (p - (hi - EDGE_ZONE)) / EDGE_ZONE) * MAX_SPEED;
            }
            if (s === 0) return 0;
            return Math.sign(s) * Math.max(1, Math.round(Math.abs(s)));
        }

        function hitCells(r) {
            var out = [];
            grid.querySelectorAll(cellSelector).forEach(function (el) {
                var b = el.getBoundingClientRect();
                if (b.right >= r.l && b.left <= r.r && b.bottom >= r.t && b.top <= r.b) out.push(el);
            });
            return out;
        }

        function clearHits() {
            lastHits.forEach(function (el) { el.classList.remove('marquee-hit'); });
            lastHits = [];
        }

        // ---------- drawing / hit testing ----------

        function drawBox(r) {
            var clip = startedInScroller && scroller ? innerRect(scroller) : viewportRect();
            var l = Math.max(r.l, clip.l), t = Math.max(r.t, clip.t);
            var rr = Math.min(r.r, clip.r), b = Math.min(r.b, clip.b);
            box.style.left = l + 'px';
            box.style.top = t + 'px';
            box.style.width = Math.max(0, rr - l) + 'px';
            box.style.height = Math.max(0, b - t) + 'px';
        }

        function update() {
            var gr = grid.getBoundingClientRect();
            lastGl = gr.left;
            lastGt = gr.top;

            // the anchor point sticks to the content, so it follows the grid while scrolling
            var ax = gr.left + sgx, ay = gr.top + sgy;
            var r = {
                l: Math.min(ax, lastX), t: Math.min(ay, lastY),
                r: Math.max(ax, lastX), b: Math.max(ay, lastY)
            };

            var now = hitCells(r);
            var nowSet = new Set(now), prevSet = new Set(lastHits);
            lastHits.forEach(function (el) { if (!nowSet.has(el)) el.classList.remove('marquee-hit'); });
            now.forEach(function (el) { if (!prevSet.has(el)) el.classList.add('marquee-hit'); });
            lastHits = now;

            drawBox(r);
        }

        function autoscroll() {
            if (scroller) {
                var v = innerRect(scroller);
                var dx = edgeSpeed(lastX, v.l, v.r), dy = edgeSpeed(lastY, v.t, v.b);
                if (dx) scroller.scrollLeft += dx;
                if (dy) scroller.scrollTop += dy;
            }
            var vp = viewportRect();
            var pdx = edgeSpeed(lastX, vp.l, vp.r), pdy = edgeSpeed(lastY, vp.t, vp.b);
            if (pdx || pdy) window.scrollBy(pdx, pdy);
        }

        function tick() {
            raf = 0;
            if (!dragging) return;
            autoscroll();
            var gr = grid.getBoundingClientRect();
            if (gr.left !== lastGl || gr.top !== lastGt) update();  // content moved -> rectangle changed
            raf = requestAnimationFrame(tick);
        }

        // ---------- mouse handling ----------

        function stopListening() {
            document.removeEventListener('mousemove', onMove, true);
            document.removeEventListener('mouseup', onUp, true);
            if (raf) { cancelAnimationFrame(raf); raf = 0; }
            document.body.classList.remove('marquee-dragging');
            if (box) { box.remove(); box = null; }
        }

        function onMove(e) {
            if (!pressed) return;
            lastX = e.clientX;
            lastY = e.clientY;
            if (!dragging) {
                if (Math.abs(lastX - (sgx + lastGl)) < THRESHOLD && Math.abs(lastY - (sgy + lastGt)) < THRESHOLD) return;
                dragging = true;
                document.body.classList.add('marquee-dragging');
                var sel = window.getSelection();
                if (sel) sel.removeAllRanges();
                box = document.createElement('div');
                box.className = 'marquee-box';
                document.body.appendChild(box);
                raf = requestAnimationFrame(tick);
            }
            update();
        }

        function onUp() {
            var wasDragging = dragging;
            var ids = lastHits.map(function (el) { return parseInt(el.getAttribute(cellAttr), 10); });
            pressed = false;
            dragging = false;
            stopListening();
            clearHits();
            if (!wasDragging) return;

            // swallow the click that follows the mouseup so the drag itself does not toggle a checkbox
            var swallow = function (ev) { ev.stopPropagation(); ev.preventDefault(); };
            window.addEventListener('click', swallow, true);
            setTimeout(function () { window.removeEventListener('click', swallow, true); }, 0);

            if (ids.length) {
                grid.dispatchEvent(new CustomEvent(eventName, { detail: { ids: ids } }));
            }
        }

        function onDown(e) {
            if (e.button !== 0 || !grid.isConnected) return;
            var t = e.target;
            if (!(t instanceof Element)) return;
            if (t.closest(IGNORE) || onScrollbar(e)) return;

            var gr = grid.getBoundingClientRect();
            lastGl = gr.left;
            lastGt = gr.top;
            lastX = e.clientX;
            lastY = e.clientY;
            sgx = lastX - gr.left;
            sgy = lastY - gr.top;
            scroller = findScroller(grid);
            startedInScroller = !!scroller && scroller.contains(t);
            pressed = true;
            dragging = false;
            document.addEventListener('mousemove', onMove, true);
            document.addEventListener('mouseup', onUp, true);
        }

        area.addEventListener('mousedown', onDown);
        registry[key] = function () {
            area.removeEventListener('mousedown', onDown);
            pressed = false;
            dragging = false;
            stopListening();
            clearHits();
        };
    }

    init();
}
