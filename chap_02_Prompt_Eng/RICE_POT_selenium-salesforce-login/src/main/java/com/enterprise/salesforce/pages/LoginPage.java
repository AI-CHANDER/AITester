package com.enterprise.salesforce.pages;

import com.enterprise.salesforce.utils.ConfigReader;
import org.openqa.selenium.By;
import org.openqa.selenium.NoSuchElementException;
import org.openqa.selenium.StaleElementReferenceException;
import org.openqa.selenium.TimeoutException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebDriverException;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.FindBy;
import org.openqa.selenium.support.PageFactory;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

import java.time.Duration;

public class LoginPage {

    private static final String ERROR_MESSAGE_XPATH = "//div[@id='error']";
    private static final String SECURITY_CHALLENGE_XPATH = "//div[contains(@class,'secur') and contains(@class,'overlay')]";

    private final WebDriver driver;
    private final WebDriverWait wait;

    @FindBy(xpath = "//input[@id='username']")
    private WebElement usernameInput;

    @FindBy(xpath = "//input[@id='password']")
    private WebElement passwordInput;

    @FindBy(xpath = "//input[@id='rememberUn']")
    private WebElement rememberMeCheckbox;

    @FindBy(xpath = "//input[@id='Login']")
    private WebElement loginButton;

    @FindBy(xpath = ERROR_MESSAGE_XPATH)
    private WebElement errorMessageElement;

    public LoginPage(WebDriver driver) {
        this.driver = driver;
        this.wait = new WebDriverWait(driver, Duration.ofSeconds(ConfigReader.getExplicitWaitSeconds()));
        PageFactory.initElements(driver, this);
    }

    public void enterUsername(String username) {
        try {
            waitForClickable(usernameInput);
            usernameInput.clear();
            usernameInput.sendKeys(username);
        } catch (TimeoutException | StaleElementReferenceException e) {
            throw new org.openqa.selenium.WebDriverException("Failed to enter username", e);
        }
    }

    public void enterPassword(String password) {
        try {
            waitForClickable(passwordInput);
            passwordInput.clear();
            passwordInput.sendKeys(password);
        } catch (TimeoutException | StaleElementReferenceException e) {
            throw new org.openqa.selenium.WebDriverException("Failed to enter password", e);
        }
    }

    public void checkRememberMe() {
        try {
            waitForClickable(rememberMeCheckbox);
            if (!rememberMeCheckbox.isSelected()) {
                rememberMeCheckbox.click();
            }
        } catch (TimeoutException | StaleElementReferenceException e) {
            throw new org.openqa.selenium.WebDriverException("Failed to select remember me checkbox", e);
        }
    }

    public void clickLogin() {
        try {
            waitForClickable(loginButton);
            loginButton.click();
        } catch (TimeoutException | StaleElementReferenceException e) {
            throw new org.openqa.selenium.WebDriverException("Failed to click login button", e);
        }
    }

    public boolean isErrorDisplayed() {
        try {
            waitForVisible(errorMessageElement);
            return true;
        } catch (TimeoutException e) {
            return false;
        }
    }

    public String getErrorMessage() {
        try {
            if (isErrorDisplayed()) {
                return errorMessageElement.getText();
            }
            throw new NoSuchElementException("Login error message not displayed");
        } catch (StaleElementReferenceException e) {
            throw new org.openqa.selenium.WebDriverException("Failed to read error message", e);
        }
    }

    public boolean isSecurityChallengePresent() {
        try {
            return driver.findElements(By.xpath(SECURITY_CHALLENGE_XPATH)).size() > 0;
        } catch (WebDriverException e) {
            return false;
        }
    }

    public void doLogin(String username, String password) {
        enterUsername(username);
        enterPassword(password);
        clickLogin();
    }

    public String getCurrentUrl() {
        return driver.getCurrentUrl();
    }

    private void waitForClickable(WebElement element) {
        wait.until(ExpectedConditions.elementToBeClickable(element));
    }

    private void waitForVisible(WebElement element) {
        wait.until(ExpectedConditions.visibilityOf(element));
    }
}
