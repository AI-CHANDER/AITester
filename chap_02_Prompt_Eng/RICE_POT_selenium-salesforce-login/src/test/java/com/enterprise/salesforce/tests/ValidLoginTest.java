package com.enterprise.salesforce.tests;

import com.enterprise.salesforce.base.BaseTest;
import com.enterprise.salesforce.pages.LoginPage;
import com.enterprise.salesforce.utils.ConfigReader;
import org.openqa.selenium.TimeoutException;
import org.openqa.selenium.WebDriverException;
import org.testng.Assert;
import org.testng.annotations.Test;

public class ValidLoginTest extends BaseTest {

    @Test(description = "Verify login with valid credentials", groups = {"login", "valid"})
    public void verifyValidLogin() {
        try {
            LoginPage loginPage = new LoginPage(driver);
            loginPage.doLogin(ConfigReader.getUsername(), ConfigReader.getPassword());
            if (loginPage.isSecurityChallengePresent()) {
                Assert.fail("Security challenge (CAPTCHA/verification) blocked automated login");
            }
            String currentUrl = loginPage.getCurrentUrl();
            boolean loggedIn = currentUrl.contains("my.salesforce.com")
                    || currentUrl.contains("lightning.force.com")
                    || currentUrl.contains("salesforce.com/setup");
            Assert.assertTrue(loggedIn,
                    "Expected post-login URL but was: " + currentUrl);
        } catch (TimeoutException e) {
            Assert.fail("Login page did not load within timeout", e);
        } catch (WebDriverException e) {
            Assert.fail("WebDriver failure during valid login: " + e.getMessage(), e);
        }
    }
}
