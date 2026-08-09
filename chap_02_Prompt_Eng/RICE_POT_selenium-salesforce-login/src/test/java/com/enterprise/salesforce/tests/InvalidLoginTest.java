package com.enterprise.salesforce.tests;

import com.enterprise.salesforce.base.BaseTest;
import com.enterprise.salesforce.pages.LoginPage;
import org.openqa.selenium.TimeoutException;
import org.openqa.selenium.WebDriverException;
import org.testng.Assert;
import org.testng.annotations.Test;

public class InvalidLoginTest extends BaseTest {

    private static final String EXPECTED_ERROR = "Please check your username and password. If you still can't log in, contact your Salesforce administrator.";

    @Test(description = "Verify login with invalid credentials shows error", groups = {"login", "invalid"})
    public void verifyInvalidLoginShowsError() {
        try {
            LoginPage loginPage = new LoginPage(driver);
            loginPage.enterUsername("invalid.user@example.com");
            loginPage.enterPassword("invalid-password-123");
            loginPage.clickLogin();

            boolean errorDisplayed = loginPage.isErrorDisplayed();
            Assert.assertTrue(errorDisplayed, "Error message was not displayed for invalid login");

            String actualError = loginPage.getErrorMessage();
            Assert.assertEquals(actualError, EXPECTED_ERROR,
                    "Unexpected error message for invalid login");
        } catch (TimeoutException e) {
            Assert.fail("Invalid login error did not appear within timeout", e);
        } catch (WebDriverException e) {
            Assert.fail("WebDriver failure during invalid login: " + e.getMessage(), e);
        }
    }
}
