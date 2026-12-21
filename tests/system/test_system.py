import shutil
import time
from pathlib import Path

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


@pytest.fixture
def cleanup_project():
    project_path = Path.home() / "Desktop" / "chomoto" / "automated_test"

    yield project_path

    if project_path.exists() and project_path.is_dir():
        try:
            shutil.rmtree(project_path)
            print(f"\nSuccessfully cleaned up: {project_path}")
        except Exception as e:
            print(f"\nFailed to delete {project_path}: {e}")


def highlight(element):
    """Adds a temporary red border to an element to show what Selenium is looking at."""
    driver = element.parent
    driver.execute_script("arguments[0].style.border='3px solid red'", element)
    time.sleep(0.5)  # Pause so you can see the highlight
    driver.execute_script("arguments[0].style.border='0px'", element)


def get_dropdown_by_column_name(column_name):
    return (
        f"//div[contains(@class, 'table-cell-header') and contains(., '{column_name}')]"
        "/following-sibling::div[contains(@class, 'select-table-cell')][1]"
        "//div[contains(@class, 'q-field__control')]"
    )


def get_row_for_alternative(driver, alt_name):
    wait = WebDriverWait(driver, 10)
    xpath = f"//div[contains(@class, 'grid-row')][div[contains(text(), '{alt_name}')]]"

    # Warte, bis das Element wirklich im DOM vorhanden ist
    return wait.until(EC.presence_of_element_located((By.XPATH, xpath)))


def toggle_influence_factor(driver, wait, alternative_name, factor_name):
    wait.until(EC.presence_of_element_located((By.CLASS_NAME, "table-card")))

    headers = driver.find_elements(
        By.XPATH, "//div[contains(@class, 'table-cell-header') and not(contains(@class, 'left-0'))]"
    )
    num_cols = len(headers)

    col_index = -1
    for i, header in enumerate(headers):
        if factor_name in header.text:
            col_index = i
            break

    row_labels = driver.find_elements(
        By.XPATH,
        "//div[contains(@class, 'table-cell') and contains(@class, 'left-0') and not(contains(@class, 'table-cell-header'))]",
    )

    row_index = -1
    target_row_label = None
    for i, label in enumerate(row_labels):
        if label.text.strip() == str(alternative_name):
            row_index = i
            target_row_label = label
            break

    if row_index == -1 or col_index == -1:
        found_rows = [r.text for r in row_labels]
        found_cols = [h.text for h in headers]
        raise Exception(
            f"Coord Error: Wanted ({alternative_name}/{factor_name}). \nFound Rows: {found_rows}\nFound Cols: {found_cols}"
        )

    checkbox_xpath = f"./following-sibling::div[{col_index + 1}]//input[@type='checkbox']"
    checkbox = target_row_label.find_element(By.XPATH, checkbox_xpath)

    highlight(checkbox)
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", checkbox)
    driver.execute_script("arguments[0].click();", checkbox)

    wait.until(EC.staleness_of(target_row_label))


def next_page(driver):
    wait = WebDriverWait(driver, 15)
    next_button_first_page = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[descendant::*[contains(text(), 'Next')]]"))
    )
    highlight(next_button_first_page)
    next_button_first_page.click()
    return


# Note, that you need to have Google Chrome installed, in order for this test to work.
# The assertions in this test are implicit, since it fails, whenever something it expects e.g. a button isn't there.
@pytest.mark.skip(reason="will open actual window")
def test_workflow(driver, system_server, cleanup_project):
    # This will now open a REAL Chrome window
    try:
        driver.get(f"{system_server}/start")
        wait = WebDriverWait(driver, 10)

        wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Chomoto')]")))
        # create a new project
        new_project_button = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//button[descendant::*[contains(text(), 'New Project')]]"))
        )
        highlight(new_project_button)
        new_project_button.click()

        # enter project name
        input_field = wait.until(
            EC.visibility_of_element_located(
                (
                    By.XPATH,
                    "//label[contains(., 'Project name')]//input | //*[contains(text(), 'Project name')]/following::input[1]",
                )
            )
        )
        highlight(input_field)
        driver.execute_script("arguments[0].value = arguments[1];", input_field, "automated_test")
        # Trigger a 'change' event manually so NiceGUI's binding notices the change
        driver.execute_script("arguments[0].dispatchEvent(new Event('input', { bubbles: True }));", input_field)
        driver.execute_script("arguments[0].dispatchEvent(new Event('change', { bubbles: True }));", input_field)
        assert input_field.get_attribute("value") == "automated_test"

        # select file
        select_file_button = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//button[descendant::*[contains(text(), 'Select input file')]]"))
        )
        highlight(select_file_button)
        select_file_button.click()

        wait.until(EC.url_contains("/data_load"))

        wait.until(
            EC.visibility_of_element_located((By.XPATH, "//*[contains(text(), 'Project created successfully')]"))
        )

        # go to the next page
        next_page(driver)

        # Select PersonID
        wait.until(EC.presence_of_all_elements_located((By.CLASS_NAME, "table-cell-header")))

        headers = driver.find_elements(By.CLASS_NAME, "table-cell-header")
        pers_id_column_index = -1

        for i, header in enumerate(headers):
            if "ID" in header.text:
                pers_id_column_index = i
                break

        if pers_id_column_index == -1:
            raise Exception("Could not find header 'ID'")

        select_cells = wait.until(EC.visibility_of_all_elements_located((By.CLASS_NAME, "select-table-cell")))

        target_select_container_pers = select_cells[pers_id_column_index]
        drop_col_1 = target_select_container_pers.find_element(By.CLASS_NAME, "q-field__control")

        highlight(drop_col_1)
        driver.execute_script("arguments[0].scrollIntoView(true);", drop_col_1)
        driver.execute_script("arguments[0].click();", drop_col_1)

        option_xpath = "//div[contains(@class, 'q-menu')]//div[contains(@class, 'q-item__label') and contains(., 'ID')]"
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "q-menu")))
        option_element = wait.until(EC.element_to_be_clickable((By.XPATH, option_xpath)))
        highlight(option_element)
        driver.execute_script("arguments[0].click();", option_element)

        # select categorical column
        wait.until(EC.invisibility_of_element_located((By.CLASS_NAME, "q-menu")))
        fresh_headers = driver.find_elements(By.CLASS_NAME, "table-cell-header")
        fresh_select_cells = driver.find_elements(By.CLASS_NAME, "select-table-cell")

        cat_column_index = -1
        for i, header in enumerate(fresh_headers):
            if "time_air" in header.text:
                cat_column_index = i
                break

        if cat_column_index == -1:
            raise Exception("Could not find header 'time_air'")

        target_select_container_cat = fresh_select_cells[cat_column_index]
        drop_col_2 = target_select_container_cat.find_element(By.CLASS_NAME, "q-field__control")
        highlight(drop_col_2)
        driver.execute_script("arguments[0].scrollIntoView(true);", drop_col_2)
        driver.execute_script("arguments[0].click();", drop_col_2)

        option_xpath_cat = (
            "//div[contains(@class, 'q-menu')]//div[contains(@class, 'q-item__label') and contains(., 'Categorical')]"
        )
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "q-menu")))
        option_element_cat = wait.until(EC.element_to_be_clickable((By.XPATH, option_xpath_cat)))
        highlight(option_element_cat)
        driver.execute_script("arguments[0].click();", option_element_cat)

        # go to the next page
        next_page(driver)

        # select availability for alternative 3 and set it as reference
        alt_to_find = "3"
        target_row = get_row_for_alternative(driver, alt_to_find)

        availability_select = target_row.find_elements(By.CLASS_NAME, "select-table-cell")[1]
        highlight(availability_select)

        driver.execute_script("arguments[0].click();", availability_select)

        option_xpath = "//div[contains(@class, 'q-item__label') and contains(., 'av_car')]"
        wait.until(EC.element_to_be_clickable((By.XPATH, option_xpath))).click()

        wait.until(EC.staleness_of(target_row))

        new_row = get_row_for_alternative(driver, alt_to_find)

        ref_checkbox = new_row.find_element(By.CSS_SELECTOR, "input[type='checkbox']")
        highlight(ref_checkbox)

        if not ref_checkbox.is_selected():
            driver.execute_script("arguments[0].click();", ref_checkbox)

        time.sleep(1)

        # go to the next page
        next_page(driver)

        # skip labels for now
        time.sleep(1)
        # go to the next page
        next_page(driver)

        # select a reference
        select_element = wait.until(EC.element_to_be_clickable((By.CLASS_NAME, "select-reference")))

        highlight(select_element)
        driver.execute_script("arguments[0].click();", select_element)

        wait.until(EC.visibility_of_element_located((By.CLASS_NAME, "q-menu")))

        option_xpath = "//div[contains(@class, 'q-item__label')]//*[text()='50'] | //div[contains(@class, 'q-item__label') and text()='2']"
        option_to_click = wait.until(EC.element_to_be_clickable((By.XPATH, option_xpath)))
        highlight(option_to_click)

        driver.execute_script("arguments[0].click();", option_to_click)
        wait.until(EC.invisibility_of_element_located((By.CLASS_NAME, "q-menu")))

        # go the next page
        time.sleep(1)
        next_page(driver)

        # select influences
        toggle_influence_factor(driver, wait, "3", "time_car")
        toggle_influence_factor(driver, wait, "4", "time_bus")
        toggle_influence_factor(driver, wait, "3", "cost_car")
        toggle_influence_factor(driver, wait, "1", "time_air")

        # go the next page
        next_page(driver)
        time.sleep(1)
        next_page(driver)

        # start calculation
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "button-primary")))
        start_button = wait.until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    "//button[contains(@class, 'button-primary') and not(contains(., 'Show results')) and not(contains(., 'Adjust parameters'))]",
                )
            )
        )
        # highlight(start_button)
        # driver.execute_script("arguments[0].click();", start_button)

        # wait.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Calculation in progress...')]")))

        # wait_long = WebDriverWait(driver, 30)
        # wait_long.until(EC.presence_of_element_located((By.XPATH, "//*[contains(text(), 'Calculation finished!')]")))

        # wait.until(EC.visibility_of_element_located((By.XPATH, f"//button[contains(., 'Show results')]")))

    except Exception as e:
        print(f"Test failed. Current Page Source: {driver.page_source[:200]}")
        # This sleep lets you manually inspect the window before the test ends
        time.sleep(10)
        raise e
