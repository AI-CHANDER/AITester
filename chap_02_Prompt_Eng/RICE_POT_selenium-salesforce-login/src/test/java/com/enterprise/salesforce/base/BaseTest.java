package com.enterprise.salesforce.base;

import com.enterprise.salesforce.utils.ConfigReader;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebDriverException;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.testng.annotations.AfterTest;
import org.testng.annotations.BeforeTest;

import java.time.Duration;

public class BaseTest {

    protected WebDriver driver;

    @BeforeTest
    public void setUp() {
        try {
            ChromeOptions options = new ChromeOptions();
            options.addArguments("--start-maximized");
            options.addArguments("--disable-notifications");
            driver = new ChromeDriver(options);
            driver.manage().timeouts().pageLoadTimeout(Duration.ofSeconds(ConfigReader.getExplicitWaitSeconds()));
            driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(ConfigReader.getExplicitWaitSeconds()));
            driver.get(ConfigReader.getUrl());
        } catch (WebDriverException e) {
            throw new RuntimeException("Failed to initialize browser session", e);
        }
    }

    @AfterTest
    public void tearDown() {
        try {
            if (driver != null) {
                driver.quit();
            }
        } catch (WebDriverException e) {
            throw new RuntimeException("Failed to close browser session", e);
        }
    }
}
