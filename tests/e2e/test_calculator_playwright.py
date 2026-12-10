import json
from uuid import uuid4

import pytest
from playwright.sync_api import Page, expect
import requests


# ---------------------------------------------------------------------------
# Helper Fixture
# ---------------------------------------------------------------------------

@pytest.fixture
def authenticated_dashboard(page: Page, fastapi_server: str) -> Page:
    """
    Registers a test user, logs in, stores the access token,
    and opens the calculator dashboard.
    """
    base_url = fastapi_server.rstrip("/")

    user_data = {
        "first_name": "Playwright",
        "last_name": "Tester",
        "email": f"playwright_{uuid4().hex[:10]}@example.com",
        "username": f"playwright_{uuid4().hex[:10]}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!"
    }

    # Register the user
    register_response = requests.post(
        f"{base_url}/auth/register",
        json=user_data
    )
    assert register_response.status_code == 201, register_response.text

    # Log in
    login_response = requests.post(
        f"{base_url}/auth/login",
        json={
            "username": user_data["username"],
            "password": user_data["password"]
        }
    )
    assert login_response.status_code == 200, login_response.text

    token_data = login_response.json()

    # Store authentication information before the dashboard loads
    page.add_init_script(
        f"""
        localStorage.setItem(
            'access_token',
            {json.dumps(token_data['access_token'])}
        );
        localStorage.setItem(
            'username',
            {json.dumps(user_data['username'])}
        );
        """
    )

    # Open the dashboard
    page.goto(f"{base_url}/dashboard")

    expect(page.locator("#calculationForm")).to_be_visible()

    return page


# ---------------------------------------------------------------------------
# Test Dashboard and Basic Arithmetic Operations
# ---------------------------------------------------------------------------

def test_dashboard_loads_after_login(authenticated_dashboard: Page):
    """Test that an authenticated user can access the dashboard."""

    page = authenticated_dashboard

    expect(page.locator("#calculationForm")).to_be_visible()
    expect(page.locator("#calcType")).to_be_visible()
    expect(page.locator("#calcInputs")).to_be_visible()


@pytest.mark.parametrize(
    "operation, inputs, expected_result",
    [
        ("addition", "10, 3, 2", "15"),
        ("subtraction", "10, 3, 2", "5"),
        ("multiplication", "2, 3, 4", "24"),
        ("division", "100, 2, 5", "10"),
    ]
)
def test_basic_calculations(
    authenticated_dashboard: Page,
    operation: str,
    inputs: str,
    expected_result: str
):
    """Test basic arithmetic operations through the dashboard."""

    page = authenticated_dashboard

    # Select the calculation type
    page.locator("#calcType").select_option(operation)

    # Enter the calculation inputs
    page.locator("#calcInputs").fill(inputs)

    # Submit the calculation
    page.get_by_role("button", name="Calculate").click()

    # Verify the success message
    success_alert = page.locator("#successAlert")
    success_message = page.locator("#successMessage")

    expect(success_alert).to_be_visible()
    expect(success_message).to_contain_text("Calculation complete:")
    expect(success_message).to_contain_text(expected_result)


# ---------------------------------------------------------------------------
# History and Viewing Calculations
# ---------------------------------------------------------------------------

def test_calculation_appears_in_history(authenticated_dashboard: Page):
    """Test that a newly created calculation appears in dashboard history."""

    page = authenticated_dashboard

    # Create a calculation
    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("7, 5")
    page.get_by_role("button", name="Calculate").click()

    # Verify calculation succeeds
    expect(page.locator("#successAlert")).to_be_visible()
    expect(page.locator("#successMessage")).to_contain_text("12")

    # Verify calculation appears in history
    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="addition"
    )

    expect(calculation_row).to_be_visible()
    expect(calculation_row).to_contain_text("7, 5")
    expect(calculation_row).to_contain_text("12")


def test_view_calculation_details(authenticated_dashboard: Page):
    """Test that a user can open and view an individual calculation."""

    page = authenticated_dashboard

    # Create a calculation
    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("2, 3")
    page.get_by_role("button", name="Calculate").click()

    # Verify calculation succeeds
    expect(page.locator("#successAlert")).to_be_visible()
    expect(page.locator("#successMessage")).to_contain_text("5")

    # Find the calculation in history
    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="addition"
    )

    expect(calculation_row).to_be_visible()

    # Click the View link
    calculation_row.locator('a[href^="/dashboard/view/"]').click()

    # Verify the calculation details page loads
    expect(page).to_have_url(
        __import__("re").compile(r".*/dashboard/view/.*")
    )

    expect(page.locator("#calculationCard")).to_be_visible()

    # Verify calculation details
    details = page.locator("#calcDetails")

    expect(details).to_contain_text("addition")
    expect(details).to_contain_text("2, 3")
    expect(details).to_contain_text("5")

    # Verify visual representation
    visual = page.locator("#calculationVisual")

    expect(visual).to_contain_text("2")
    expect(visual).to_contain_text("+")
    expect(visual).to_contain_text("3")
    expect(visual).to_contain_text("5")



# ---------------------------------------------------------------------------
# Editing Calculations
# ---------------------------------------------------------------------------

def test_edit_calculation_loads_existing_values(authenticated_dashboard: Page):
    """Test that the edit page displays the existing calculation values."""

    page = authenticated_dashboard

    # Create an addition calculation
    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("5, 10")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#successAlert")).to_be_visible()

    # Open the edit page from calculation history
    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="addition"
    )
    expect(calculation_row).to_be_visible()

    calculation_row.locator('a[href*="/dashboard/edit/"]').click()

    # Verify the edit form loads with the existing values
    expect(page.locator("#editCard")).to_be_visible()
    expect(page.locator("#calcType")).to_have_value("addition")
    expect(page.locator("#calcInputs")).to_have_value("5, 10")


def test_update_calculation(authenticated_dashboard: Page):
    """Test that a user can update calculation inputs and save the result."""

    page = authenticated_dashboard

    # Create an addition calculation: 5 + 10 = 15
    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("5, 10")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#successAlert")).to_be_visible()

    # Open the edit page
    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="addition"
    )
    expect(calculation_row).to_be_visible()

    calculation_row.locator('a[href*="/dashboard/edit/"]').click()

    # Wait for edit form
    expect(page.locator("#editCard")).to_be_visible()

    # Change inputs from 5 + 10 to 20 + 30
    page.locator("#calcInputs").fill("20, 30")

    # Verify live preview
    expect(page.locator("#previewResult")).to_contain_text("50")

    # Save changes
    page.get_by_role("button", name="Save Changes").click()

    # Verify redirect to calculation details
    expect(page).to_have_url(
        __import__("re").compile(r".*/dashboard/view/.*"),
        timeout=5000
    )

    # Verify updated calculation details
    expect(page.locator("#calculationCard")).to_be_visible()

    details = page.locator("#calcDetails")
    expect(details).to_contain_text("addition")
    expect(details).to_contain_text("20, 30")
    expect(details).to_contain_text("50")


# ---------------------------------------------------------------------------
# Deleting Calculations
# ---------------------------------------------------------------------------

def test_delete_calculation(authenticated_dashboard: Page):
    page = authenticated_dashboard

    # Create a calculation
    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("5, 10")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#successAlert")).to_be_visible()
    expect(page.locator("#successMessage")).to_contain_text("15")

    # Find the calculation and open its details
    calculation_row = page.locator("#calculationsTable tr").filter(
        has_text="addition"
    )
    expect(calculation_row).to_be_visible()
    calculation_row.locator('a[href*="/dashboard/view/"]').click()

    # Wait for the calculation details to load
    expect(page.locator("#calculationCard")).to_be_visible()

    # Accept the delete confirmation dialog
    page.on("dialog", lambda dialog: dialog.accept())
    page.locator("#deleteBtn").click()

    # Verify that the user is redirected to the dashboard
    expect(page).to_have_url(
        __import__("re").compile(r".*/dashboard$"),
        timeout=5000
    )

    # Verify that the calculation no longer appears in history
    deleted_row = page.locator("#calculationsTable tr").filter(
        has_text="addition"
    )
    expect(deleted_row).to_have_count(0)



# ---------------------------------------------------------------------------
# Validation and Error Handling Calculations
# ---------------------------------------------------------------------------

def test_invalid_inputs(authenticated_dashboard: Page):
    page = authenticated_dashboard

    page.locator("#calcType").select_option("addition")
    page.locator("#calcInputs").fill("abc, 5")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text("valid numbers")
    expect(page.locator("#successAlert")).not_to_be_visible()


def test_division_by_zero(authenticated_dashboard: Page):
    page = authenticated_dashboard

    page.locator("#calcType").select_option("division")
    page.locator("#calcInputs").fill("10, 0")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#successAlert")).not_to_be_visible()


def test_modulus_by_zero(authenticated_dashboard: Page):
    page = authenticated_dashboard

    page.locator("#calcType").select_option("modulus")
    page.locator("#calcInputs").fill("10, 0")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#successAlert")).not_to_be_visible()


# ---------------------------------------------------------------------------
# Test for Exponent and Modulus
# ---------------------------------------------------------------------------

def test_exponentiation(authenticated_dashboard: Page):
    """Test exponentiation through the dashboard."""

    page = authenticated_dashboard

    page.locator("#calcType").select_option("exponentiation")
    page.locator("#calcInputs").fill("2, 3")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#successAlert")).to_be_visible()
    expect(page.locator("#successMessage")).to_contain_text("8")

def test_exponentiation_invalid_input(authenticated_dashboard: Page):
    """Test exponentiation with invalid input."""

    page = authenticated_dashboard

    page.locator("#calcType").select_option("exponentiation")
    page.locator("#calcInputs").fill("2, abc")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#successAlert")).not_to_be_visible()

def test_modulus(authenticated_dashboard: Page):
    """Test modulus through the dashboard."""

    page = authenticated_dashboard

    page.locator("#calcType").select_option("modulus")
    page.locator("#calcInputs").fill("10, 3")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#successAlert")).to_be_visible()
    expect(page.locator("#successMessage")).to_contain_text("1")

def test_modulus_by_zero(authenticated_dashboard: Page):
    """Test modulus with a zero divisor."""

    page = authenticated_dashboard

    page.locator("#calcType").select_option("modulus")
    page.locator("#calcInputs").fill("10, 0")
    page.get_by_role("button", name="Calculate").click()

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#successAlert")).not_to_be_visible()