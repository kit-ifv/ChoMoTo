/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    // Pfade zu deinen Python-Dateien
    "../**/*.py",
    "../../**/*.py",
    "./**/*.py"
  ],
  theme: {
    extend: {
      colors: {
        // Hinweis: In v4 überschreiben CSS-Variablen in der input.css diese Werte oft.
        // Es ist besser, die Farben direkt in der input.css (siehe oben) zu definieren.
        'brand-blue': '#0047AB',
        'brand-gold': '#D4AF37',
      },
    },
  },
  plugins: [],
}