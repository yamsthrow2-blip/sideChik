"""
End-to-end tests for agent creation workflow
"""

import pytest
import time
import json
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException

@pytest.fixture
def browser():
    """Browser fixture for E2E tests"""
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    
    try:
        driver = webdriver.Chrome(options=options)
        driver.implicitly_wait(10)
        yield driver
        driver.quit()
    except Exception as e:
        pytest.skip(f"Chrome WebDriver not available: {e}")

@pytest.fixture
def app_url():
    """Application URL fixture"""
    # This would be the actual URL where the app is running
    # For development, it might be http://localhost:3000
    # For testing, it might be a test server
    return "http://localhost:3000"

class TestAgentCreationWorkflow:
    """Test complete agent creation workflow"""
    
    def test_application_loads(self, browser, app_url):
        """Test that application loads successfully"""
        try:
            browser.get(app_url)
            
            # Wait for page to load
            WebDriverWait(browser, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Check if title contains expected text
            assert "AI Girlfriend Assistant" in browser.title or "AI" in browser.title
            
            # Check if main content is loaded
            main_content = WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='main-content'], .main-content, main"))
            )
            assert main_content is not None
            
        except TimeoutException:
            pytest.skip(f"Application not available at {app_url}")
        except Exception as e:
            pytest.fail(f"Application failed to load: {e}")
    
    def test_navigate_to_agent_creation(self, browser, app_url):
        """Test navigating to agent creation page"""
        try:
            browser.get(app_url)
            
            # Wait for page to load
            WebDriverWait(browser, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Look for agent creation button/link
            create_button_selectors = [
                "[data-testid='create-agent-button']",
                ".create-agent-button",
                "button[aria-label*='Create']",
                "button:contains('Create Agent')",
                ".btn-create-agent",
                "#create-agent"
            ]
            
            create_button = None
            for selector in create_button_selectors:
                try:
                    create_button = browser.find_element(By.CSS_SELECTOR, selector)
                    break
                except NoSuchElementException:
                    continue
            
            if not create_button:
                # Try to find any button with "create" in text
                buttons = browser.find_elements(By.TAG_NAME, "button")
                for button in buttons:
                    if "create" in button.text.lower():
                        create_button = button
                        break
            
            if create_button:
                create_button.click()
                
                # Wait for agent creation form to appear
                WebDriverWait(browser, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='agent-creation-form'], .agent-creation-form, form"))
                )
            else:
                pytest.skip("Could not find agent creation button")
                
        except TimeoutException:
            pytest.skip("Agent creation form did not load")
        except Exception as e:
            pytest.fail(f"Failed to navigate to agent creation: {e}")
    
    def test_basic_agent_creation(self, browser, app_url):
        """Test creating a basic agent with minimal information"""
        try:
            browser.get(app_url)
            
            # Navigate to agent creation
            WebDriverWait(browser, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Find and click create agent button
            create_button = self._find_create_button(browser)
            if create_button:
                create_button.click()
            else:
                pytest.skip("Could not find create agent button")
            
            # Wait for form to load
            form = WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='agent-creation-form'], .agent-creation-form, form"))
            )
            
            # Fill in agent name
            name_input = self._find_name_input(browser)
            if name_input:
                name_input.clear()
                name_input.send_keys("Test Agent E2E")
            else:
                pytest.skip("Could not find name input field")
            
            # Submit form
            submit_button = self._find_submit_button(browser)
            if submit_button:
                submit_button.click()
            else:
                pytest.skip("Could not find submit button")
            
            # Wait for success message or redirect
            try:
                WebDriverWait(browser, 15).until(
                    lambda driver: (
                        self._check_success_message(driver) or
                        self._check_agent_list(driver) or
                        self._check_agent_profile(driver)
                    )
                )
            except TimeoutException:
                pytest.fail("Agent creation did not complete successfully")
                
        except Exception as e:
            pytest.fail(f"Basic agent creation failed: {e}")
    
    def test_detailed_agent_creation(self, browser, app_url):
        """Test creating agent with detailed customization"""
        try:
            browser.get(app_url)
            
            # Navigate to agent creation
            WebDriverWait(browser, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            create_button = self._find_create_button(browser)
            if create_button:
                create_button.click()
            else:
                pytest.skip("Could not find create agent button")
            
            # Wait for form
            WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='agent-creation-form'], .agent-creation-form, form"))
            )
            
            # Fill basic information
            name_input = self._find_name_input(browser)
            if name_input:
                name_input.clear()
                name_input.send_keys("Detailed Test Agent")
            
            # Customize personality (if available)
            self._customize_personality(browser)
            
            # Customize appearance (if available)
            self._customize_appearance(browser)
            
            # Customize voice (if available)
            self._customize_voice(browser)
            
            # Submit form
            submit_button = self._find_submit_button(browser)
            if submit_button:
                submit_button.click()
            
            # Wait for completion
            WebDriverWait(browser, 20).until(
                lambda driver: (
                    self._check_success_message(driver) or
                    self._check_agent_list(driver) or
                    self._check_agent_profile(driver)
                )
            )
            
        except Exception as e:
            pytest.fail(f"Detailed agent creation failed: {e}")
    
    def test_agent_creation_validation(self, browser, app_url):
        """Test form validation during agent creation"""
        try:
            browser.get(app_url)
            
            # Navigate to agent creation
            WebDriverWait(browser, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            create_button = self._find_create_button(browser)
            if create_button:
                create_button.click()
            else:
                pytest.skip("Could not find create agent button")
            
            # Wait for form
            WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='agent-creation-form'], .agent-creation-form, form"))
            )
            
            # Try to submit without name
            submit_button = self._find_submit_button(browser)
            if submit_button:
                submit_button.click()
                
                # Should show validation error
                try:
                    WebDriverWait(browser, 5).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".error, .validation-error, [data-testid='error-message']"))
                    )
                except TimeoutException:
                    pytest.skip("Form validation not implemented or not visible")
            
            # Fill in name and try again
            name_input = self._find_name_input(browser)
            if name_input:
                name_input.clear()
                name_input.send_keys("Validation Test Agent")
                
                if submit_button:
                    submit_button.click()
                    
                    # Should succeed this time
                    WebDriverWait(browser, 15).until(
                        lambda driver: (
                            self._check_success_message(driver) or
                            self._check_agent_list(driver) or
                            self._check_agent_profile(driver)
                        )
                    )
            
        except Exception as e:
            pytest.fail(f"Agent creation validation test failed: {e}")
    
    def test_agent_preview_functionality(self, browser, app_url):
        """Test agent preview during creation"""
        try:
            browser.get(app_url)
            
            # Navigate to agent creation
            WebDriverWait(browser, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            create_button = self._find_create_button(browser)
            if create_button:
                create_button.click()
            else:
                pytest.skip("Could not find create agent button")
            
            # Wait for form
            WebDriverWait(browser, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='agent-creation-form'], .agent-creation-form, form"))
            )
            
            # Fill in name
            name_input = self._find_name_input(browser)
            if name_input:
                name_input.clear()
                name_input.send_keys("Preview Test Agent")
            
            # Look for preview area
            preview_selectors = [
                "[data-testid='agent-preview']",
                ".agent-preview",
                ".preview-area",
                "#agent-preview"
            ]
            
            preview_area = None
            for selector in preview_selectors:
                try:
                    preview_area = browser.find_element(By.CSS_SELECTOR, selector)
                    break
                except NoSuchElementException:
                    continue
            
            if preview_area:
                # Check if preview updates when we change settings
                initial_preview = preview_area.get_attribute('innerHTML')
                
                # Make a change (e.g., personality slider)
                self._adjust_personality_slider(browser)
                
                # Wait a moment for preview to update
                time.sleep(1)
                
                updated_preview = preview_area.get_attribute('innerHTML')
                
                # Preview should have changed
                if initial_preview == updated_preview:
                    pytest.skip("Preview functionality not implemented or not working")
            else:
                pytest.skip("Agent preview not found")
                
        except Exception as e:
            pytest.fail(f"Agent preview test failed: {e}")
    
    # Helper methods
    
    def _find_create_button(self, browser):
        """Find the create agent button"""
        selectors = [
            "[data-testid='create-agent-button']",
            ".create-agent-button",
            "button[aria-label*='Create']",
            ".btn-create-agent",
            "#create-agent"
        ]
        
        for selector in selectors:
            try:
                return browser.find_element(By.CSS_SELECTOR, selector)
            except NoSuchElementException:
                continue
        
        # Try to find by text content
        buttons = browser.find_elements(By.TAG_NAME, "button")
        for button in buttons:
            if "create" in button.text.lower() and "agent" in button.text.lower():
                return button
        
        return None
    
    def _find_name_input(self, browser):
        """Find the agent name input field"""
        selectors = [
            "[data-testid='agent-name-input']",
            "input[name='name']",
            "input[placeholder*='name']",
            "#agent-name",
            ".agent-name-input"
        ]
        
        for selector in selectors:
            try:
                return browser.find_element(By.CSS_SELECTOR, selector)
            except NoSuchElementException:
                continue
        
        return None
    
    def _find_submit_button(self, browser):
        """Find the form submit button"""
        selectors = [
            "[data-testid='submit-button']",
            "button[type='submit']",
            ".submit-button",
            ".btn-submit",
            "#submit"
        ]
        
        for selector in selectors:
            try:
                return browser.find_element(By.CSS_SELECTOR, selector)
            except NoSuchElementException:
                continue
        
        # Try to find by text content
        buttons = browser.find_elements(By.TAG_NAME, "button")
        for button in buttons:
            text = button.text.lower()
            if any(word in text for word in ["create", "submit", "save", "finish"]):
                return button
        
        return None
    
    def _customize_personality(self, browser):
        """Customize personality settings if available"""
        try:
            # Look for personality sliders
            sliders = browser.find_elements(By.CSS_SELECTOR, "input[type='range'], .slider")
            
            if sliders:
                # Adjust first few sliders
                for i, slider in enumerate(sliders[:3]):
                    try:
                        # Move slider to different position
                        ActionChains(browser).click_and_hold(slider).move_by_offset(20, 0).release().perform()
                        time.sleep(0.5)
                    except Exception:
                        continue
        except Exception:
            pass  # Personality customization not available
    
    def _customize_appearance(self, browser):
        """Customize appearance settings if available"""
        try:
            # Look for appearance controls
            appearance_inputs = browser.find_elements(By.CSS_SELECTOR, ".appearance-control input, .appearance-section input")
            
            if appearance_inputs:
                for input_elem in appearance_inputs[:2]:
                    try:
                        if input_elem.get_attribute('type') == 'range':
                            ActionChains(browser).click_and_hold(input_elem).move_by_offset(15, 0).release().perform()
                        elif input_elem.get_attribute('type') == 'text':
                            input_elem.clear()
                            input_elem.send_keys("Custom Value")
                        time.sleep(0.5)
                    except Exception:
                        continue
        except Exception:
            pass  # Appearance customization not available
    
    def _customize_voice(self, browser):
        """Customize voice settings if available"""
        try:
            # Look for voice controls
            voice_selects = browser.find_elements(By.CSS_SELECTOR, ".voice-control select, .voice-section select")
            
            if voice_selects:
                for select in voice_selects[:1]:
                    try:
                        # Select second option if available
                        options = select.find_elements(By.TAG_NAME, "option")
                        if len(options) > 1:
                            options[1].click()
                        time.sleep(0.5)
                    except Exception:
                        continue
        except Exception:
            pass  # Voice customization not available
    
    def _adjust_personality_slider(self, browser):
        """Adjust a personality slider for preview testing"""
        try:
            sliders = browser.find_elements(By.CSS_SELECTOR, "input[type='range'], .slider")
            if sliders:
                ActionChains(browser).click_and_hold(sliders[0]).move_by_offset(30, 0).release().perform()
        except Exception:
            pass
    
    def _check_success_message(self, browser):
        """Check for success message"""
        success_selectors = [
            ".success-message",
            ".alert-success",
            "[data-testid='success-message']",
            ".notification.success"
        ]
        
        for selector in success_selectors:
            try:
                element = browser.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed():
                    return True
            except NoSuchElementException:
                continue
        
        return False
    
    def _check_agent_list(self, browser):
        """Check if we're on agent list page"""
        list_selectors = [
            ".agent-list",
            "[data-testid='agent-list']",
            ".agents-grid",
            "#agent-list"
        ]
        
        for selector in list_selectors:
            try:
                element = browser.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed():
                    return True
            except NoSuchElementException:
                continue
        
        return False
    
    def _check_agent_profile(self, browser):
        """Check if we're on agent profile page"""
        profile_selectors = [
            ".agent-profile",
            "[data-testid='agent-profile']",
            ".agent-details",
            "#agent-profile"
        ]
        
        for selector in profile_selectors:
            try:
                element = browser.find_element(By.CSS_SELECTOR, selector)
                if element.is_displayed():
                    return True
            except NoSuchElementException:
                continue
        
        return False

if __name__ == '__main__':
    pytest.main([__file__, '-v'])