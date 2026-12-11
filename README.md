# FastAPI Calculator Application

## Project Overview

The FastAPI Calculator Application is a web-based calculator that allows registered users to perform mathematical operations and manage their calculation history. Users can create an account, log in, perform calculations, retrieve previous results, update existing calculations, and delete calculations through a browser-based interface.

The application is built with FastAPI and uses PostgreSQL for database storage, Redis for token blacklisting, and JWT authentication to secure protected endpoints. The frontend provides registration, login, and calculator functionality, while the backend handles calculation logic, data validation, authentication, and database operations.

The project emphasizes reliable application development through automated testing, containerization, and continuous integration and deployment (CI/CD).

## Features
- **User Registration and Authentication**: Allows users to create accounts and log in using their email address and password.
- **JWT Authentication**: Uses JSON Web Tokens to authenticate users and protect application endpoints.
- **Redis Token Blacklisting**: Supports invalidating authentication tokens.
- **Arithmetic Operations**: Supports addition, subtraction, multiplication, and division.
- **Advanced Operations**: Includes exponentiation and modulus.
- **Calculation History**: Allows users to view previously performed calculations.
- **Calculation Management**: Supports creating, retrieving, updating, and deleting calculations.
- **Input Validation**: Uses Pydantic schemas to validate incoming data and handle invalid inputs.
- **Frontend Interface**: Provides browser-based pages for registration, login, and calculator functionality.
- **Automated Testing**: Uses pytest, pytest-cov, and Playwright for unit, integration, and end-to-end testing.
- **Docker Containerization**: Uses Docker Compose to run the application and supporting services.
- **Continuous Integration and Deployment**: Uses GitHub Actions to automate testing, security scanning, and Docker image deployment.

## Installation Instructions

### Clone the Repository

Clone the project from GitHub:
```bash
git clone git@github.com:ps22373/final_proj.git
cd final_proj
```

If you already have the project locally, navigate to its root directory:
```bash
cd ~/projects/final_proj
```

---
### Install Python 3.10+

- **MacOS (Homebrew)**

```bash
brew install python
```

- **Windows**

Download and install [Python for Windows](https://www.python.org/downloads/).  
Make sure you **check the box** `Add Python to PATH` during setup.

**Verify Python:**

```bash
python3 --version
```
or
```bash
python --version
```
---
### Create a Virtual Environment (Optional but Recommended)

Creating a virtual environment is recommended to keep project dependencies separate from other Python projects.

```bash
python3 -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate.bat  # Windows
```
---
### Install Packages/Dependencies

```bash
pip install -r requirements.txt
```

## Running the Application

### Start Docker Desktop

Make sure Docker Desktop is installed and running before starting the application.

### Build and Start the Containers

From the project's root directory, run:
```bash
docker compose up --build
```
This command builds the application image and starts the services configured in Docker Compose, including the FastAPI application, PostgreSQL database, and pgAdmin.


### Access the Application

Once the containers are running, the application and supporting services can be accessed at the following addresses:

| Service        | URL          |
| -------------- | ------------ |
| FastAPI Application          | http://localhost:8000 |
| Interactive API Documentation (Swagger)  | http://localhost:8000/docs |
| Registration Page  | http://localhost:8000/register      |
| Login Page  | http://localhost:8000/login      |
| pgAdmin  | http://localhost:5050      |

### Using the Application

1. Navigate to the registration page to create a new user account.
2. Enter the required registration information and submit the form.
3. Navigate to the login page and authenticate using the registered email address and password.
4. After successful login, the frontend stores the authentication token in the browser's local storage.
5. Use the calculator interface to perform mathematical operations and manage calculation history.

The application uses JWT authentication to protect user-specific functionality. Authenticated users can create calculations, view their calculation history, retrieve individual calculations, update existing calculations, and delete calculations.

### Stopping the Application

To stop the running containers, execute:
```bash
docker compose down
```
To stop the containers and remove their associated volumes, including persisted database data, execute:
```bash
docker compose down -v
```
Note: The second command deletes the persisted database data, so it should only be used when that data is no longer needed.

## Testing Instructions

The project uses pytest to run automated tests and pytest-cov to measure code coverage. The test suite is organized into three categories: unit tests, integration tests, and end-to-end (E2E) tests.

Before running tests locally, make sure the project dependencies are installed and the required PostgreSQL test database is available.

### Configure the Test Database

The application uses environment variables to configure database connections. When running tests directly from the local Python environment, configure the database URLs to point to the local PostgreSQL instance.

**Mac / Linux**

```bash
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_db
export TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_test_db
```

**Windows PowerShell**

```bash
$env:DATABASE_URL="postgresql://postgres:postgres@localhost:5432/fastapi_db"
$env:TEST_DATABASE_URL="postgresql://postgres:postgres@localhost:5432/fastapi_test_db"
```

Make sure PostgreSQL is running and that both databases exist before executing the tests. The test database should be used for test execution rather than the application's regular database.

### Install the Playwright Browser

The project uses Playwright to run browser-based E2E tests.

Install the Chromium browser:
```bash
playwright install chromium
```
On Linux, if browser system dependencies are missing, use:
```bash
playwright install --with-deps chromium
```

### Run All Tests

To execute the complete test suite from the project root:
```bash
pytest
```
This runs all tests discovered by pytest using the configuration in pytest.ini.

### Run Individual Test Categories

Tests can also be executed separately to make it easier to identify problems.

**Unit Tests**

Unit tests verify individual functions, methods, and components independently. They cover calculation logic, authentication functionality, schemas, and other application components.
```bash
pytest tests/unit/ -v
```

**Integration Tests**

Integration tests verify that different parts of the application work together correctly. These tests cover interactions between API routes, application logic, schemas, and database functionality.
```bash
pytest tests/integration/ -v
```

**End-to-End (E2E) Tests**

E2E tests use Playwright to interact with the application through a browser. They verify that frontend functionality works correctly from the user's perspective.
```bash
pytest tests/e2e/ -v
```

The E2E tests cover scenarios such as:
- Successfully creating a calculation.
- Retrieving an existing calculation.
- Updating a calculation.
- Deleting a calculation.
- Handling invalid calculation inputs.
- Rejecting unauthorized access.
- Displaying appropriate success and error messages.

### Measure Test Coverage

The project uses pytest-cov to measure how much of the application code is executed during testing.

To generate a terminal coverage report:
```bash
pytest --cov=app --cov-report=term-missing
```
The report displays the percentage of covered code for each application file and identifies lines that were not executed during testing.

To generate an HTML coverage report:
```bash
pytest --cov=app --cov-report=html
```
After running the command, open the generated report:
```bash
htmlcov/index.html
```
The HTML report provides a detailed view of coverage by file and highlights covered and uncovered lines of code.

## Continuous Integration and Deployment (CI/CD)

The project uses GitHub Actions to automate testing, security scanning, and deployment. The workflow is configured to run when code is pushed to or a pull request is opened against the main branch.

### Workflow Process

1. **Testing**: Sets up the Python environment, installs project dependencies, and executes the automated test suites.

2. **Security Scanning**: Builds the Docker image and uses Trivy to scan for high and critical security vulnerabilities.

3. **Deployment**: After the testing and security jobs succeed on the main branch, the workflow builds and pushes the Docker image to Docker Hub.

This workflow helps identify problems early, checks that changes do not break existing functionality, and automates the process of publishing updated Docker images.

## Docker Hub

The project's Docker image is published on Docker Hub:

**Repository**: https://hub.docker.com/r/ps223/final_proj

To pull the latest image:
```bash
docker pull ps223/final_proj:latest
```
The repository also contains versioned images associated with GitHub commits.