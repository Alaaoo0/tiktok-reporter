import json, time, random, os, sys
from concurrent.futures import ThreadPoolExecutor
import threading
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import *

LIVE_URL = os.getenv("LIVE_URL", "")
DURATION_MIN = int(os.getenv("DURATION_MIN", "30"))
TOTAL_VIEWERS = int(os.getenv("TOTAL_VIEWERS", "50"))
MAX_CONCURRENT = 2  # الحد الأقصى للمتصفحات المتزامنة
COOKIES_DIR = "./cookies"
PROXIES_FILE = "proxies.txt"

TZ = os.getenv("TZ", "Europe/Vienna")
LANG = os.getenv("LANG_LOCALE", "de-AT")
LAT_LON = os.getenv("GEO_LOCATION", "48.2082,16.3738")

COMMENTS = ["🔥", "❤️", "Super!", "Geil", "Toll", "go go go", "👏", "💯", "Weiter so", "Wahnsinn"]

CHROME_BIN  = "/data/data/com.termux/files/usr/lib/chromium/chrome"
DRIVER_BIN  = "/data/data/com.termux/files/usr/lib/chromium/chromedriver"

active_count = 0
lock = threading.Lock()

def load_proxies():
    if not os.path.isfile(PROXIES_FILE): return []
    out = []
    with open(PROXIES_FILE) as f:
        for line in f:
            s = line.strip()
            if s and not s.startswith("#"): out.append(s)
    return out

def build_driver(proxy=None):
    opts = Options()
    opts.binary_location = CHROME_BIN
    opts.add_argument("--headless=new")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    
    # أوامر آمنة لتخفيف الرام
    opts.add_argument("--js-flags=--max-old-space-size=128")
    opts.add_argument("--disable-extensions")
    opts.add_argument("--disable-background-networking")
    opts.add_argument("--disable-default-apps")
    opts.add_argument("--disable-sync")
    opts.add_argument("--metrics-recording-only")
    opts.add_argument("--mute-audio")

    opts.add_argument("--window-size=412,915")
    opts.add_argument("--lang=" + LANG)
    opts.add_argument("--user-data-dir=" + os.path.join(os.environ.get("TMPDIR", "/tmp"), "chrome-" + str(random.randint(100000,999999))))
    opts.add_argument("--user-agent=Mozilla/5.0 (Linux; Android 14; SM-S928B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    if proxy:
        opts.add_argument("--proxy-server=" + proxy)

    service = Service(DRIVER_BIN)
    d = webdriver.Chrome(service=service, options=opts)
    
    try:
        d.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"})
        d.execute_cdp_cmd("Emulation.setTimezoneOverride", {"timezoneId": TZ})
        if "," in LAT_LON:
            lat, lon = [float(x) for x in LAT_LON.split(",")]
            d.execute_cdp_cmd("Emulation.setGeolocationOverride", {"latitude": lat, "longitude": lon, "accuracy": 100})
    except: pass
    return d

def load_cookies(driver, path):
    driver.get("https://www.tiktok.com")
    time.sleep(3)
    try:
        with open(path) as f: cookies = json.load(f)
        for c in cookies:
            try: driver.add_cookie({"name": c["name"], "value": c["value"], "domain": c.get("domain", ".tiktok.com"), "path": c.get("path", "/")})
            except: pass
    except Exception as e:
        print(f"    [x] cookie error: {e}")
    driver.refresh()
    time.sleep(3)

def is_logged_in(driver):
    try:
        WebDriverWait(driver, 8).until(EC.presence_of_element_located((By.CSS_SELECTOR, "[data-e2e='profile-icon'], [data-e2e='top-avatar']")))
        return True
    except: return False

def do_like(driver, tag):
    try:
        btn = driver.find_element(By.CSS_SELECTOR, "[data-e2e='live-like-btn'], [data-e2e='like-button']")
        for _ in range(random.randint(3, 8)):
            btn.click(); time.sleep(random.uniform(0.1, 0.3))
        print(f"{tag} liked")
    except:
        try:
            video = driver.find_element(By.TAG_NAME, "video")
            for _ in range(random.randint(3, 5)):
                driver.execute_script("arguments[0].dispatchEvent(new MouseEvent('dblclick', {bubbles: true}))", video)
                time.sleep(0.2)
            print(f"{tag} liked (fallback)")
        except: pass

def do_comment(driver, tag):
    try:
        inp = driver.find_element(By.CSS_SELECTOR, "[data-e2e='comment-input'], div[contenteditable='true']")
        inp.click(); time.sleep(random.uniform(0.5, 1.5))
        msg = random.choice(COMMENTS)
        inp.send_keys(msg); time.sleep(random.uniform(0.3, 0.8))
        inp.send_keys(Keys.RETURN)
        print(f"{tag} commented: {msg}")
    except: pass

def viewer(cookie_file, proxy, duration_min, live_url, idx):
    global active_count
    tag = f"[v{idx}]"
    print(f"{tag} started (proxy={proxy or 'direct'})")
    
    driver = None
    try:
        driver = build_driver(proxy)
        load_cookies(driver, cookie_file)
        if not is_logged_in(driver):
            print(f"{tag} session invalid"); return
            
        driver.get(live_url)
        time.sleep(random.uniform(8, 15))
        
        try:
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, "[data-e2e='live-video'], video, [data-e2e='live-room']")))
            print(f"{tag} watching live")
        except:
            print(f"{tag} live element not detected, staying anyway")

        start = time.time()
        last_like = 0
        last_comment = 0
        
        while time.time() - start < duration_min * 60:
            now = time.time()
            if now - last_like > random.uniform(20, 50):
                do_like(driver, tag); last_like = now
            if now - last_comment > random.uniform(120, 300):
                do_comment(driver, tag); last_comment = now
            time.sleep(random.uniform(5, 12))
            
        print(f"{tag} finished after {duration_min}min")
    except Exception as e:
        print(f"{tag} error: {e}")
    finally:
        if driver:
            try: driver.quit()
            except: pass
        with lock:
            active_count -= 1

def main():
    global active_count
    if not LIVE_URL:
        print("[x] set LIVE_URL"); sys.exit(1)
    if not os.path.isdir(COOKIES_DIR):
        print("[x] cookies dir missing"); sys.exit(1)
    
    files = [f for f in os.listdir(COOKIES_DIR) if f.endswith(".json")]
    if not files:
        print("[x] no cookie files"); sys.exit(1)
    
    if len(files) < TOTAL_VIEWERS:
        print(f"[!] Warning: You requested {TOTAL_VIEWERS} viewers but only have {len(files)} cookie files.")

    proxies = load_proxies()
    if not proxies and TZ == "Europe/Vienna":
        print("[!] Warning: Target is Austria but NO proxies loaded. Viewers will use device IP (not Austria).")

    print(f"[*] Target: {TOTAL_VIEWERS} viewers | Max Concurrent: {MAX_CONCURRENT} | Duration: {DURATION_MIN}min")
    
    started = 0
    with ThreadPoolExecutor(max_workers=MAX_CONCURRENT) as ex:
        for i in range(TOTAL_VIEWERS):
            while active_count >= MAX_CONCURRENT:
                time.sleep(2)
                
            cookie = os.path.join(COOKIES_DIR, files[i % len(files)])
            proxy = proxies[i % len(proxies)] if proxies else None
            
            with lock:
                active_count += 1
            
            ex.submit(viewer, cookie, proxy, DURATION_MIN, LIVE_URL, i + 1)
            started += 1
            
            time.sleep(random.uniform(10, 30))

    print("\n[done] all viewers finished")

if __name__ == "__main__":
    main()
