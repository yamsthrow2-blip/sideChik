# AI Girlfriend Assistant - Testing Suite

This directory contains the comprehensive testing suite for the AI Girlfriend Assistant application. The tests are organized into multiple categories to ensure thorough coverage of all application components.

## Test Structure

```
tests/
├── unit/                   # Unit tests for individual components
├── integration/            # Integration tests for component interactions
├── api/                   # API endpoint tests
├── frontend/              # Frontend/UI tests
├── performance/           # Performance and load tests
├── security/              # Security and vulnerability tests
├── e2e/                   # End-to-end workflow tests
├── reports/               # Test reports and coverage data
├── fixtures/              # Test data and fixtures
├── conftest.py           # Pytest configuration and fixtures
├── pytest.ini           # Pytest settings
├── requirements.txt      # Testing dependencies
├── test_runner.py        # Main test runner script
└── README.md            # This file
```

## Quick Start

### 1. Install Dependencies

```bash
# Install testing dependencies
pip install -r tests/requirements.txt

# Install Chrome WebDriver for E2E tests
# On Windows:
# Download from https://chromedriver.chromium.org/
# On macOS:
brew install chromedriver
# On Ubuntu:
sudo apt-get install chromium-chromedriver
```

### 2. Run All Tests

```bash
# Run comprehensive test suite
python tests/test_runner.py

# Or run with pytest directly
pytest tests/ -v
```

### 3. Run Specific Test Categories

```bash
# Unit tests only
pytest tests/unit/ -v

# API tests only
pytest tests/api/ -v

# End-to-end tests only
pytest tests/e2e/ -v
```

## Test Categories

### Unit Tests (`tests/unit/`)

Test individual components in isolation:

- **Model Tests**: Data models, validation, serialization
- **Service Tests**: Business logic, algorithms, utilities
- **Component Tests**: Individual functions and classes

**Example:**
```bash
pytest tests/unit/test_agent_models.py -v
```

### Integration Tests (`tests/integration/`)

Test component interactions and data flow:

- **API Integration**: Backend API with database
- **Model Integration**: AI models with services
- **Database Integration**: Data persistence and retrieval

**Example:**
```bash
pytest tests/integration/test_api_integration.py -v
```

### API Tests (`tests/api/`)

Test REST API endpoints:

- **CRUD Operations**: Create, read, update, delete
- **Validation**: Input validation and error handling
- **Authentication**: Security and permissions
- **Performance**: Response times and throughput

**Example:**
```bash
pytest tests/api/test_agents_api.py -v
```

### Frontend Tests (`tests/frontend/`)

Test user interface components:

- **Component Tests**: React component functionality
- **User Interaction**: Form handling, navigation
- **State Management**: Application state changes
- **Responsive Design**: Different screen sizes

**Example:**
```bash
# Run with npm (if using Jest/Vitest)
cd electron-app && npm test

# Or with pytest for Selenium tests
pytest tests/frontend/ -v
```

### Performance Tests (`tests/performance/`)

Test application performance:

- **Load Testing**: High concurrent user simulation
- **Stress Testing**: Resource limits and breaking points
- **Memory Testing**: Memory usage and leak detection
- **Response Time**: API and UI response times

**Example:**
```bash
pytest tests/performance/ -v -m performance
```

### Security Tests (`tests/security/`)

Test security vulnerabilities:

- **Input Validation**: SQL injection, XSS prevention
- **Authentication**: Login security, session management
- **File Security**: Upload validation, path traversal
- **Data Protection**: Encryption, sensitive data handling

**Example:**
```bash
pytest tests/security/ -v -m security
```

### End-to-End Tests (`tests/e2e/`)

Test complete user workflows:

- **Agent Creation**: Full agent creation process
- **Conversation Flow**: Complete chat interactions
- **Settings Management**: Configuration changes
- **Image Generation**: Full image creation workflow

**Example:**
```bash
pytest tests/e2e/test_agent_creation_workflow.py -v
```

## Test Markers

Use pytest markers to run specific test types:

```bash
# Run only unit tests
pytest -m unit

# Run only API tests
pytest -m api

# Run only fast tests (exclude slow ones)
pytest -m "not slow"

# Run tests that require GPU
pytest -m requires_gpu

# Run security tests
pytest -m security
```

## Configuration

### Environment Variables

Set these environment variables for testing:

```bash
# Test database (optional)
export TEST_DATABASE_URL="sqlite:///test.db"

# API base URL
export TEST_API_URL="http://localhost:8000"

# Frontend URL
export TEST_FRONTEND_URL="http://localhost:3000"

# Test data directory
export TEST_DATA_DIR="tests/fixtures"

# Enable debug mode
export TEST_DEBUG=true
```

### Test Configuration Files

- **`pytest.ini`**: Main pytest configuration
- **`conftest.py`**: Shared fixtures and setup
- **`.env.test`**: Test environment variables

## Writing Tests

### Unit Test Example

```python
import pytest
from myapp.models import AgentProfile

class TestAgentProfile:
    def test_agent_creation(self):
        agent = AgentProfile(name="Test Agent")
        assert agent.name == "Test Agent"
        assert agent.id is not None
    
    def test_agent_validation(self):
        with pytest.raises(ValueError):
            AgentProfile(name="")  # Empty name should fail
```

### API Test Example

```python
import pytest
import requests

@pytest.fixture
def api_client():
    return requests.Session()

def test_create_agent(api_client):
    response = api_client.post(
        "http://localhost:8000/api/agents",
        json={"name": "Test Agent"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Test Agent"
```

### E2E Test Example

```python
import pytest
from selenium import webdriver

@pytest.fixture
def browser():
    driver = webdriver.Chrome()
    yield driver
    driver.quit()

def test_agent_creation_workflow(browser):
    browser.get("http://localhost:3000")
    
    # Find and click create button
    create_btn = browser.find_element(By.ID, "create-agent")
    create_btn.click()
    
    # Fill form and submit
    name_input = browser.find_element(By.NAME, "name")
    name_input.send_keys("Test Agent")
    
    submit_btn = browser.find_element(By.TYPE, "submit")
    submit_btn.click()
    
    # Verify success
    success_msg = browser.find_element(By.CLASS_NAME, "success")
    assert "created successfully" in success_msg.text
```

## Test Data and Fixtures

### Using Fixtures

```python
@pytest.fixture
def sample_agent():
    return {
        "name": "Test Agent",
        "personality": {"openness": 0.8},
        "appearance": {"height": 170}
    }

def test_with_fixture(sample_agent):
    # Use the fixture data
    assert sample_agent["name"] == "Test Agent"
```

### Test Data Files

Store test data in `tests/fixtures/`:

```
tests/fixtures/
├── agents/
│   ├── basic_agent.json
│   └── detailed_agent.json
├── conversations/
│   └── sample_conversation.json
└── images/
    └── test_avatar.png
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Test Suite

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install -r tests/requirements.txt
    
    - name: Run tests
      run: python tests/test_runner.py
    
    - name: Upload test reports
      uses: actions/upload-artifact@v3
      with:
        name: test-reports
        path: tests/reports/
```

## Test Reports

Test reports are generated in `tests/reports/`:

- **`test_report_YYYYMMDD_HHMMSS.html`**: HTML test report
- **`test_report_YYYYMMDD_HHMMSS.json`**: JSON test results
- **`coverage.html`**: Code coverage report
- **`pytest_report.json`**: Detailed pytest results

### Viewing Reports

```bash
# Open HTML report in browser
open tests/reports/test_report_latest.html

# View JSON report
cat tests/reports/test_report_latest.json | jq .
```

## Performance Testing

### Load Testing Example

```python
import pytest
import asyncio
import aiohttp
from concurrent.futures import ThreadPoolExecutor

@pytest.mark.performance
async def test_api_load():
    """Test API under load"""
    
    async def make_request():
        async with aiohttp.ClientSession() as session:
            async with session.get('http://localhost:8000/api/health') as response:
                return response.status
    
    # Run 100 concurrent requests
    tasks = [make_request() for _ in range(100)]
    results = await asyncio.gather(*tasks)
    
    # All should succeed
    assert all(status == 200 for status in results)
```

### Memory Testing

```python
import pytest
import psutil
import gc

@pytest.mark.performance
def test_memory_usage():
    """Test memory usage doesn't exceed limits"""
    
    process = psutil.Process()
    initial_memory = process.memory_info().rss
    
    # Perform memory-intensive operation
    large_data = [i for i in range(1000000)]
    
    peak_memory = process.memory_info().rss
    memory_increase = peak_memory - initial_memory
    
    # Clean up
    del large_data
    gc.collect()
    
    # Memory increase should be reasonable
    assert memory_increase < 100 * 1024 * 1024  # 100MB limit
```

## Debugging Tests

### Running Single Test with Debug

```bash
# Run single test with verbose output
pytest tests/unit/test_agent_models.py::TestAgentProfile::test_agent_creation -v -s

# Run with debugger
pytest tests/unit/test_agent_models.py::TestAgentProfile::test_agent_creation --pdb

# Run with coverage
pytest tests/unit/test_agent_models.py --cov=python_backend --cov-report=html
```

### Debug Configuration

```python
import pytest
import logging

# Enable debug logging in tests
logging.basicConfig(level=logging.DEBUG)

@pytest.fixture(autouse=True)
def debug_mode():
    """Enable debug mode for all tests"""
    import os
    os.environ['DEBUG'] = 'true'
```

## Best Practices

### Test Organization

1. **One test class per component**
2. **Descriptive test names**
3. **Arrange-Act-Assert pattern**
4. **Independent tests** (no dependencies between tests)
5. **Clean up resources** in fixtures

### Test Data

1. **Use factories** for generating test data
2. **Isolate test data** from production data
3. **Clean up** test data after tests
4. **Use realistic data** that matches production patterns

### Performance

1. **Mark slow tests** with `@pytest.mark.slow`
2. **Use fixtures** to avoid repeated setup
3. **Parallel execution** for independent tests
4. **Mock external services** to avoid network delays

### Maintenance

1. **Regular test review** and cleanup
2. **Update tests** when code changes
3. **Monitor test performance** and execution time
4. **Keep dependencies** up to date

## Troubleshooting

### Common Issues

**Tests fail with "Module not found":**
```bash
# Add project root to Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
```

**Selenium tests fail:**
```bash
# Update ChromeDriver
pip install --upgrade webdriver-manager

# Run in headless mode
export HEADLESS=true
```

**Database tests fail:**
```bash
# Reset test database
rm -f test.db
python -c "from app.database import init_db; init_db()"
```

**API tests timeout:**
```bash
# Start backend server
cd python-backend && python -m uvicorn api.main:app --reload

# Check if server is running
curl http://localhost:8000/api/health
```

### Getting Help

1. **Check test logs** in `tests/reports/`
2. **Run with verbose output** using `-v` flag
3. **Use debugger** with `--pdb` flag
4. **Check GitHub issues** for known problems
5. **Ask in project discussions** for help

## Contributing

When adding new tests:

1. **Follow naming conventions**
2. **Add appropriate markers**
3. **Include docstrings**
4. **Update this README** if needed
5. **Ensure tests pass** in CI/CD

### Test Review Checklist

- [ ] Tests are independent and can run in any order
- [ ] Test names clearly describe what is being tested
- [ ] Appropriate fixtures are used for setup/teardown
- [ ] Edge cases and error conditions are tested
- [ ] Performance implications are considered
- [ ] Tests are properly categorized with markers
- [ ] Documentation is updated if needed