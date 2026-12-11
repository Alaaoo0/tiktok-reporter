import json, time, random, os, sys
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, NoSuchElementException, ElementClickInterceptedException
)

TARGETS_FILE  = "targets.txt"
COOKIES_DIR   = "./cookies"
REPORT_REASON = os.getenv("REPORT_REASON", "fake")
ONLY_URL      = os.getenv("ONLY_URL", "").strip()
HEADLESS      = os.getenv("HEADLESS", "1") == "1"

REASON_LABELS = {
    "fake":       ["التظاهر بأنك شخص آخر", "انتحال شخصية", "حساب مزيف", "Fake account", "Impersonation", "Fake"],
    "minor":      ["قد يكون المستخدم غير المستخدم أقل من 13 عاما", "سلامة الأطفال", "Under 13", "Minor safety"],
    "harassment": ["الكراهية والتحرش", "معلومات ملف شخصي غير لائقة", "Harassment", "Bullying", "مضايقة", "تنمّر"],
    "hate":       ["الكراهية والتحرش", "Hate speech", "Hate", "خطاب كراهية"],
    "violence":   ["العنف أو الإساءة", "Violence", "Graphic content", "عنف"],
    "nudity":     ["المحتوى الجنسي", "Nudity", "Sexual content", "محتوى جنسي"],
    "spam":       ["محتوى مضلل أو من إنتاج الذكاء الاصطناعي", "Spam", "Scam", "محتوى مزعج", "احتيال"],
    "drugs":      ["المخدرات", "Drugs", "Controlled substances", "مخدرات"],
    "self_harm":  ["الانتحار وإيذاء النفس", "Suicide", "Self-harm"],
}

def build_driver():
    opts = Options()
    if HEADLESS: opts.add_argument("--headless=new")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--disable-notifications")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1366,900")
    opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    d = webdriver.Chrome(options=opts)
    d.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": """
        Object.defineProperty(navigator,'webdriver',{get:()=>undefined});
        Object.defineProperty(navigator,'plugins',{get:()=>[1,2,3,4,5]});
        Object.defineProperty(navigator,'languages',{get:()=>['en-US','en','ar']});
        window.chrome={runtime:{}};
    """})
    return d

def load_cookies(driver, path):
    driver.get("https://www.tiktok.com")
    time.sleep(random.uniform(2, 4))
    with open(path, "r", encoding="utf-8") as f:
        cookies = json.load(f)
    for c in cookies:
        ck = {"name": c["name"], "value": c["value"],
              "domain": c.get("domain", ".tiktok.com"), "path": c.get("path", "/")}
        try: driver.add_cookie(ck)
        except Exception: pass
    driver.refresh()
    time.sleep(random.uniform(2, 4))

def is_logged_in(driver):
    try:
        WebDriverWait(driver, 8).until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, "[data-e2e='profile-icon'], [data-e2e='top-avatar']")))
        return True
    except TimeoutException: return False

def safe_click(driver, elem):
    try:
        elem.click()
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", elem)
        except Exception:
            driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('click', {bubbles: true}));", elem)

def find_by_labels(driver, labels):
    for label in labels:
        # Exact text or aria-label
        for xp in [f"//*[@aria-label='{label}' or @title='{label}']",
                   f"//*[normalize-space(text())='{label}']",
                   f"//*[contains(text(), '{label}')]"]:
            try: return driver.find_element(By.XPATH, xp)
            except NoSuchElementException: pass
    return None

def pick_reason_in_modal(driver):
    labels = REASON_LABELS.get(REPORT_REASON, [REPORT_REASON])
    time.sleep(random.uniform(2, 4))
    
    reason = find_by_labels(driver, labels)
    if not reason:
        print(f"    [!] reason '{REPORT_REASON}' not found")
        print("    [DEBUG] Trying to find any dialog or modal...")
        try:
            # Check if dialog exists
            dialogs = driver.find_elements(By.XPATH, "//div[@role='dialog' or contains(@class, 'Modal')]")
            if dialogs:
                print(f"    Found {len(dialogs)} dialog elements.")
                for d in dialogs:
                    print("    --- DIALOG TEXT ---")
                    print(d.text)
                    print("    -------------------")
            else:
                print("    [!] No dialogs found. Did the report menu open?")
                print("    [DEBUG] Last 500 chars of page body:")
                print(driver.find_element(By.TAG_NAME, 'body').text[-500:])
        except Exception as e:
            print(f"    [DEBUG] Error inspecting DOM: {e}")
        return False
        
    print(f"    [+] Found reason label: {reason.text}")
    safe_click(driver, reason)
    time.sleep(random.uniform(1.5, 3))
    
    submit = find_by_labels(driver, ["Submit","Send","Done","Report","Next","إرسال","تم","إبلاغ","التالي"])
    if submit:
        print(f"    [+] Found submit button: {submit.text}")
        safe_click(driver, submit)
        time.sleep(random.uniform(1.5, 3))
    else:
        print("    [!] Submit button not found after selecting reason.")
    return True

def report_profile(driver, url):
    driver.get(url); time.sleep(random.uniform(4, 7))
    
    menu = None
    try:
        menu = driver.find_element(By.CSS_SELECTOR, "[data-e2e='share-icon'], [data-e2e='more-icon']")
    except NoSuchElementException:
        menu = find_by_labels(driver, ["Share", "More", "مشاركة", "المزيد"])
        
    if not menu:
        print("    [!] profile menu button not found")
        return False
        
    print("    [+] Clicking menu button...")
    safe_click(driver, menu)
    time.sleep(random.uniform(2, 4))
    
    btn = find_by_labels(driver, ["Report","Report account","إبلاغ","الإبلاغ عن الحساب"])
    if not btn: 
        print("    [!] report button not found in dropdown")
        try:
            print("    [DEBUG] Dropdown text:")
            print(driver.find_element(By.TAG_NAME, 'body').text[-300:])
        except: pass
        return False
        
    print("    [+] Clicking report button...")
    safe_click(driver, btn)
    return pick_reason_in_modal(driver)

def report_live(driver, url):
    driver.get(url); time.sleep(random.uniform(4, 7))
    menu = find_by_labels(driver, ["More","More options","المزيد"])
    if not menu:
        try: menu = driver.find_element(By.CSS_SELECTOR, "[data-e2e='live-more-btn'], [data-e2e='more-icon']")
        except NoSuchElementException:
            print("    [!] live menu not found")
            return False
    safe_click(driver, menu); time.sleep(random.uniform(1.5, 3))
    btn = find_by_labels(driver, ["Report","Report live","إبلاغ","الإبلاغ عن البث"])
    if not btn: 
        print("    [!] live report button not found")
        return False
    safe_click(driver, btn)
    return pick_reason_in_modal(driver)

def run_account(driver, fname, targets, stats):
    load_cookies(driver, fname)
    if not is_logged_in(driver):
        print("  [!] session invalid — skipping account"); return
    for j, url in enumerate(targets, 1):
        kind = "live" if "/live" in url else "profile"
        print(f"  [{j}/{len(targets)}] {kind} -> {url}")
        try:
            ok = report_live(driver, url) if kind == "live" else report_profile(driver, url)
            if ok: stats[kind] += 1; print("    [OK]")
            else:  print("    [FAIL]")
        except Exception as e: print(f"    [ERR] {e}")
        if j < len(targets):
            time.sleep(random.uniform(8, 20))

def main():
    if ONLY_URL:
        targets = [ONLY_URL]; print(f"[*] single-target mode: {ONLY_URL}")
    else:
        targets = load_targets()
        if not targets: print(f"[x] no targets in {TARGETS_FILE}"); sys.exit(1)
        print(f"[*] multi-target mode: {len(targets)} from {TARGETS_FILE}")

    if not os.path.isdir(COOKIES_DIR):
        print(f"[x] {COOKIES_DIR} missing"); sys.exit(1)
    files = [f for f in os.listdir(COOKIES_DIR) if f.endswith(".json")]
    if not files: print("[x] no cookie files"); sys.exit(1)

    print(f"[*] {len(files)} account(s) × {len(targets)} target(s), reason={REPORT_REASON}")
    stats = {"profile": 0, "live": 0}
    for i, fname in enumerate(files, 1):
        print(f"\n=== account {i}/{len(files)}: {fname} ===")
        d = build_driver()
        try: run_account(d, os.path.join(COOKIES_DIR, fname), targets, stats)
        except Exception as e: print(f"  [x] {e}")
        finally: d.quit()
        if i < len(files):
            time.sleep(random.uniform(60, 240))
    print(f"\n[done] profile_ok={stats['profile']} live_ok={stats['live']}")

if __name__ == "__main__":
    main()
