from selenium import webdriver  # pip install selenium

from selenium.common.exceptions import *
import requests
from requests.exceptions import ConnectionError #pip install requests

from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.wait import WebDriverWait

from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

from time import sleep
from traceback import format_exc
from shutil import rmtree
import logging
import os

from settings import *
from behavior import *
from css_selectors import *

# Forces Selenium Manager to always provision "Chrome for Testing" — a
# dedicated, non-auto-updating Chrome build made for automation — instead
# of reusing whatever Chrome (if any) the user has installed. This keeps
# behavior identical and stable across every machine, regardless of which
# browser (or version) is or isn't installed.
os.environ['SE_FORCE_BROWSER_DOWNLOAD'] = 'true'
PROFILE_DIR = os.path.join(os.path.expanduser('~'), '.zapline', 'browser-profile')

def _is_whatsapp_reachable(timeout=3):
    """Verifica conectividade real com o WhatsApp Web via HTTP HEAD leve."""
    try:
        response = requests.head('https://web.whatsapp.com/', timeout=timeout, allow_redirects=True)
        return response.status_code < 500
    except requests.RequestException:
        return False

def _wait_for_selector(wait_obj, condition, selector_name, selector_value):
    """Aguarda um elemento e registra o nome exato do seletor caso falhe."""
    try:
        return wait_obj.until(condition)
    except (TimeoutException, NoSuchElementException, InvalidSelectorException) as exc:
        logging.error(
            f"[SELECTOR ERROR] Falha ao localizar o seletor '{selector_name}' "
            f"(valor: {selector_value!r}) - {type(exc).__name__}"
        )
        raise

class Browser:

    def browserSpeed(self, scaler_speed):
        global speed
        speed = scaler_speed

    def quitBrowser(self):
        try: # Tries to quit in case the browser is still open
            driver.quit()
        except: # If it's already closed, it does nothing
            pass

    def resetBrowser(self):
        self.quitBrowser() # Closes the browser first, so its files aren't locked
        sleep(1)
        rmtree(PROFILE_DIR, ignore_errors=True) # Deletes the whole profile folder (cookies, session, everything)

    def syncBrowser(self):
        global driver
        global BrowserOptions
        global BrowserService
        global wait
        global ignore

        self.quitBrowser()

        try:
            # Persistent profile folder, kept next to the ZapLine app itself — this is
            # what lets Chrome for Testing remember the WhatsApp Web login between runs.
            os.makedirs(PROFILE_DIR, exist_ok=True)

            # Configures the Browser
            BrowserOptions = Options() # Add preferences on how to open the browser
            BrowserOptions.browser_version = 'stable' # Tells Selenium Manager to manage Chrome for Testing, not the local Chrome
            BrowserOptions.add_argument('--start-maximized') # Opens maximized
            BrowserOptions.add_argument('--no-first-run') # Opens faster
            BrowserOptions.add_experimental_option('detach', True) # Doesn't quit even after the function end
            BrowserOptions.add_argument(f'--user-data-dir={PROFILE_DIR}') # Persists cookies/session between runs, keeping the WhatsApp login
            BrowserOptions.add_argument('--disable-infobars')  # faixa do Chrome for Testing
            BrowserOptions.add_experimental_option('excludeSwitches', ['enable-automation'])  # faixa de software automatizado
            BrowserService = Service()

            # Constructs the Browser (downloads Chrome for Testing on first run, then reuses the cached copy)
            driver = webdriver.Chrome(options=BrowserOptions, service=BrowserService)
            driver.get('https://web.whatsapp.com/')

            ignore = (NoSuchElementException, StaleElementReferenceException) # Ignores old or non existent elements
            wait = WebDriverWait(driver, WAIT_TIME, ignored_exceptions=ignore) # Tolerates x seconds

            # SYNC_TIME minutes to sync your WhatsApp
            _wait_for_selector(
                WebDriverWait(driver, SYNC_TIME),
                EC.element_to_be_clickable((By.CSS_SELECTOR, NEW_CHAT)),
                'NEW_CHAT',
                NEW_CHAT,
            )

        except ConnectionError: # Internet error
        
            result = CONNECTION_ERROR
            logging.error(format_exc())
            
            try: # Tries to quit in case the browser is still open
                driver.quit()
            except: # If it's already closed, it does nothing
                pass

        except Exception as e: # In case of any other error
            
            result = SYNC_ERROR
            logging.error(format_exc())
            
            try: # Tries to quit in case the browser is still open
                driver.quit()
            except: # If it's already closed, it does nothing
                pass

        else:
            # Synchronized
            result = STATUS_SYNCED
            
        return result

    def resetScreen(self):
        humanWait(speed)
        for rpt in range(4): # Resets WhatsApp's screen to the default page
            webdriver.ActionChains(driver).send_keys(Keys.ESCAPE).perform()
            sleep(random.uniform(0.10,0.13))
        humanWait(speed)

    def writeMessage(self, message):
        text_field = _wait_for_selector(
            wait,
            EC.element_to_be_clickable((By.CSS_SELECTOR, MAIN_TEXT_INPUT)),
            'MAIN_TEXT_INPUT',
            MAIN_TEXT_INPUT,
        )

        text_field.send_keys(Keys.CONTROL + "a")
        sleep(random.uniform(0.25,0.35))
        text_field.send_keys(Keys.DELETE)
        sleep(random.uniform(0.25,0.35))

        lenght_msg = len(message.split("\n"))
        count_lin = 1

        for line_of_text in message.split("\n"):
            humanType(text_field, line_of_text, speed)

            if count_lin < lenght_msg:
                text_field.send_keys(Keys.SHIFT + Keys.ENTER)

            count_lin += 1

        text_field.click()

    def insertAttachment(self, path, type):
        # Bloqueia a janela nativa de seleção de arquivos SOMENTE durante este método
        driver.execute_script("""
            window.zaplineBloquear = true;
            if (!window.zaplineInstalado) {
                window.zaplineInstalado = true;
                document.addEventListener('click', (e) => {
                    if (window.zaplineBloquear && e.target && e.target.matches && e.target.matches('input[type="file"]')) {
                        e.preventDefault();
                    }
                }, true);
                const origClick = HTMLInputElement.prototype.click;
                HTMLInputElement.prototype.click = function () {
                    if (window.zaplineBloquear && this.type === 'file') return;
                    return origClick.apply(this, arguments);
                };
            }
        """)

        try:
            attach_btt = _wait_for_selector(
                wait,
                EC.any_of(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ATTACH_PLUS_BUTTON[0])),
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ATTACH_PLUS_BUTTON[1]))
                ),
                'ATTACH_PLUS_BUTTON',
                ATTACH_PLUS_BUTTON,
            )
            humanWait(speed)
            attach_btt.click()
            humanWait(speed)

            match type:
                case 1:
                    _wait_for_selector(wait, EC.visibility_of_element_located((By.CSS_SELECTOR, IMG_VID_CATEGORY_BUTTON)), 'IMG_VID_CATEGORY_BUTTON', IMG_VID_CATEGORY_BUTTON).click()
                    humanWait(speed)
                    _wait_for_selector(wait, EC.presence_of_element_located((By.CSS_SELECTOR, IMG_VID_INPUT)), 'IMG_VID_INPUT', IMG_VID_INPUT).send_keys(path)
                case 2:
                    _wait_for_selector(wait, EC.visibility_of_element_located((By.CSS_SELECTOR, AUDIO_CATEGORY_BUTTON)), 'AUDIO_CATEGORY_BUTTON', AUDIO_CATEGORY_BUTTON).click()
                    humanWait(speed)
                    _wait_for_selector(wait, EC.presence_of_element_located((By.CSS_SELECTOR, AUDIO_INPUT)), 'AUDIO_INPUT', AUDIO_INPUT).send_keys(path)
                case 3:
                    _wait_for_selector(wait, EC.visibility_of_element_located((By.CSS_SELECTOR, FILE_CATEGORY_BUTTON)), 'FILE_CATEGORY_BUTTON', FILE_CATEGORY_BUTTON).click()
                    humanWait(speed)
                    _wait_for_selector(wait, EC.presence_of_element_located((By.CSS_SELECTOR, FILE_INPUT)), 'FILE_INPUT', FILE_INPUT).send_keys(path)
            
        finally:
            try:
                driver.execute_script("window.zaplineBloquear = false;")
            except Exception:
                pass

    def sendIt(self, element, selector_name='SEND_BUTTON'):
        send_btt = _wait_for_selector(
            wait,
            EC.any_of(
                EC.element_to_be_clickable((By.CSS_SELECTOR, element[0])),
                EC.element_to_be_clickable((By.CSS_SELECTOR, element[1]))
            ),
            selector_name,
            element,
        )
        humanWait(speed)
        send_btt.click()

    def sendContact(self, last_search, contact, mode, message, path, type): 
        # It can retry on finding a contact
        contact_search_retries = 1 

        try:        
            contact_number = str(contact[2].value)
            contact_number = ''.join(c for c in contact_number if ord(c) <= 0xFFFF)

            # Verifies if last searched contact was found
            if last_search != 'Not Found':
                #If it was, it opens the search bar again.
                _wait_for_selector(wait, EC.element_to_be_clickable((By.CSS_SELECTOR, NEW_CHAT)), 'NEW_CHAT', NEW_CHAT).click()

            humanWait(speed)

            # Inserts contact number in the search bar
            _wait_for_selector(wait, EC.element_to_be_clickable((By.CSS_SELECTOR, SEARCH_BAR)), 'SEARCH_BAR', SEARCH_BAR).click()
            search_bar = driver.switch_to.active_element
            humanType(search_bar, str(contact_number), speed)

            # Looks for a valid contact number
            while True: 

                # Searching...
                try:
                    if not driver.execute_script('return navigator.onLine'):
                        logging.warning('Sem conexão com a internet (navigator.onLine = false).')
                        return CONNECTION_ERROR

                    _wait_for_selector(
                        wait,
                        EC.any_of(
                            EC.visibility_of_element_located((By.CSS_SELECTOR, SEARCH_LOADING)),
                            EC.visibility_of_element_located((By.CSS_SELECTOR, SEARCH_FAIL)),
                            EC.visibility_of_element_located((By.CSS_SELECTOR, CHAT_LIST))
                        ),
                        'SEARCH_LOADING | SEARCH_FAIL | CHAT_LIST',
                        {
                            'SEARCH_LOADING': SEARCH_LOADING,
                            'SEARCH_FAIL': SEARCH_FAIL,
                            'CHAT_LIST': CHAT_LIST,
                        },
                    )

                except StaleElementReferenceException:
                    logging.warning('\n\nStaleElement - Retrying...\n\n')
                    humanWait(speed)

                except TimeoutException:
                    if not _is_whatsapp_reachable():
                        logging.warning('WhatsApp Web inacessível durante a busca (HTTP HEAD falhou).')
                        return CONNECTION_ERROR
                    raise

                else:
                    if driver.find_elements(By.CSS_SELECTOR, CHAT_LIST):
                        search = 'found'
                    elif driver.find_elements(By.CSS_SELECTOR, SEARCH_LOADING):
                        search = 'loading'
                    elif driver.find_elements(By.CSS_SELECTOR, SEARCH_FAIL):
                        search = 'Not Found'
                    elif not driver.execute_script('return navigator.onLine'):
                        search = 'offline'
                    else:
                        search = 'loading'  # security fallback
                        logging.warning('No elements found on chat search')

                    logging.info(search)

                    if search == 'Not Found': # No results found for 'contact_number'
                        humanWait(speed)
                        _wait_for_selector(wait, EC.element_to_be_clickable((By.CSS_SELECTOR, SEARCH_BAR_CLEAN_BUTTON)), 'SEARCH_BAR_CLEAN_BUTTON', SEARCH_BAR_CLEAN_BUTTON).click()
                        contact[3].value = '✘'
                        break

                    elif (contact_search_retries == 20) or (search == 'offline'): # Slow |OR| no connection.
                        return CONNECTION_ERROR
                        
                    elif search == 'loading': # Looking for... 
                        if contact_search_retries % 5 == 0 and not _is_whatsapp_reachable():
                            logging.warning('WhatsApp Web inacessível durante o carregamento da busca.')
                            return CONNECTION_ERROR
                        humanWait(speed) # It's still looking if the contact exists or not
                        contact_search_retries+=1

                    # Found it
                    elif search == 'found':
                        humanWait(speed)
                        search_bar.send_keys(Keys.ENTER)
                        humanWait(speed)

                        try:
                            footer = int(wait.until(EC.visibility_of_element_located((By.TAG_NAME, 'footer'))).get_attribute('childElementCount'))

                        except TimeoutException: # Retries if contact was not opened
                            logging.warning('\n\nTimeOutFooter - Retrying...\n\n')
                            search_bar.send_keys(Keys.ENTER)
                            footer = int(wait.until(EC.visibility_of_element_located((By.TAG_NAME, 'footer'))).get_attribute('childElementCount'))
                        
                        if footer == 1: # When a contact is blocked, all the child elements of the footer tag will be reduced to one 
                            self.resetScreen()
                            contact[3].value = '✘'
                            break # Doesn't send if the contact is currently blocked

                        match mode:

                            case 0: # Only message
                                self.writeMessage(message)
                                self.sendIt(MAIN_SEND_BUTTON, 'MAIN_SEND_BUTTON')

                            case 1: # Only attachment
                                self.insertAttachment(path, type)
                                self.sendIt(ATTACHMENT_SEND_BUTTON, 'ATTACHMENT_SEND_BUTTON')

                            case 2: # Message and attachment
                                self.writeMessage(message)
                                humanWait(speed)
                                self.insertAttachment(path, type)
                                self.sendIt(ATTACHMENT_SEND_BUTTON, 'ATTACHMENT_SEND_BUTTON')

                        _wait_for_selector( # Check if both the send buttons are gone
                            wait,
                            EC.all_of(
                                EC.any_of(
                                    EC.invisibility_of_element((By.CSS_SELECTOR, ATTACHMENT_SEND_BUTTON[0])),
                                    EC.invisibility_of_element((By.CSS_SELECTOR, ATTACHMENT_SEND_BUTTON[1]))
                                ),
                                EC.any_of(
                                    EC.invisibility_of_element((By.CSS_SELECTOR, MAIN_SEND_BUTTON[0])),
                                    EC.invisibility_of_element((By.CSS_SELECTOR, MAIN_SEND_BUTTON[1]))
                                ),
                                EC.element_to_be_clickable((By.CSS_SELECTOR, MAIN_TEXT_INPUT))
                            ),
                            'ATTACHMENT_SEND_BUTTON | MAIN_SEND_BUTTON | MAIN_TEXT_INPUT',
                            {
                                'ATTACHMENT_SEND_BUTTON': ATTACHMENT_SEND_BUTTON,
                                'MAIN_SEND_BUTTON': MAIN_SEND_BUTTON,
                                'MAIN_TEXT_INPUT': MAIN_TEXT_INPUT,
                            },
                        )                
                        # [ESC] is pressed, returning to the default screen                    
                        self.resetScreen()
                        contact[3].value = '✔'
                        break

        except Exception:
            # In case of error
            result = DEFAULT_ERROR
            logging.error(format_exc())

        else:
            # Search complete
            result = search

        return result