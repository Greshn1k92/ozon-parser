import json
import time
import random
import undetected_chromedriver as uc 
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC 
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, WebDriverException
from functions import collect_product_info
from datetime import datetime
import subprocess
import sys
from webdriver_manager.chrome import ChromeDriverManager
from selenium import webdriver
from selenium.webdriver.chrome.service import Service

def save_parsing_time(start_time, end_time, item_name):
    """Сохраняет информацию о времени выполнения парсинга"""
    duration = end_time - start_time
    minutes = int(duration // 60)
    seconds = int(duration % 60)
    
    parsing_info = {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "item_name": item_name,
        "duration_minutes": minutes,
        "duration_seconds": seconds,
        "total_seconds": duration
    }
    
    try:
        # Читаем существующие данные
        try:
            with open('parsing_times.json', 'r', encoding='utf-8') as f:
                times_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            times_data = []
        
        # Добавляем новые данные
        times_data.append(parsing_info)
        
        # Сохраняем обновленные данные
        with open('parsing_times.json', 'w', encoding='utf-8') as f:
            json.dump(times_data, f, indent=4, ensure_ascii=False)
            
        print(f'\n[INFO] Парсинг занял {minutes} минут {seconds} секунд')
        print(f'[INFO] Время сохранено в parsing_times.json')
    except Exception as e:
        print(f'[!] Ошибка при сохранении времени парсинга: {str(e)}')

def get_chrome_version():
    """Получает версию установленного Chrome"""
    try:
        result = subprocess.run([
            'reg', 'query', 
            'HKEY_CURRENT_USER\\Software\\Google\\Chrome\\BLBeacon', 
            '/v', 'version'
        ], capture_output=True, text=True, shell=True)
        
        if result.returncode == 0:
            version_line = [line for line in result.stdout.split('\n') if 'version' in line]
            if version_line:
                version = version_line[0].split()[-1]
                print(f'[INFO] Обнаружена версия Chrome: {version}')
                return version
    except Exception as e:
        print(f'[!] Не удалось определить версию Chrome: {e}')
    
    return None

def update_chromedriver():
    """Обновляет ChromeDriver до последней версии"""
    try:
        print('[INFO] Обновляю ChromeDriver...')
        subprocess.run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'undetected-chromedriver'], 
                      check=True, capture_output=True, text=True)
        print('[+] ChromeDriver успешно обновлён')
        return True
    except subprocess.CalledProcessError as e:
        print(f'[!] Ошибка при обновлении ChromeDriver: {e}')
        return False

def create_chrome_driver_with_webdriver_manager():
    """Создаёт Chrome WebDriver с правильной версией ChromeDriver через webdriver-manager"""
    try:
        print('[INFO] Создаю Chrome WebDriver с webdriver-manager...')
        
        # Получаем путь к ChromeDriver через webdriver-manager
        chrome_driver_path = ChromeDriverManager().install()
        print(f'[INFO] ChromeDriver найден по пути: {chrome_driver_path}')
        
        # Исправляем путь - ищем chromedriver.exe в директории
        import os
        if os.path.isdir(chrome_driver_path):
            # Если это директория, ищем chromedriver.exe внутри
            for file in os.listdir(chrome_driver_path):
                if file == 'chromedriver.exe':
                    chrome_driver_path = os.path.join(chrome_driver_path, file)
                    break
            else:
                # Если не нашли chromedriver.exe, пробуем найти в подпапках
                for root, dirs, files in os.walk(chrome_driver_path):
                    if 'chromedriver.exe' in files:
                        chrome_driver_path = os.path.join(root, 'chromedriver.exe')
                        break
        
        print(f'[INFO] Используем ChromeDriver: {chrome_driver_path}')
        
        # Настраиваем опции Chrome
        options = webdriver.ChromeOptions()
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-popup-blocking')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-web-security')
        options.add_argument('--disable-features=VizDisplayCompositor')
        options.add_argument(f'user-agent={get_random_user_agent()}')
        
        # Создаём сервис с правильным путём к ChromeDriver
        service = Service(chrome_driver_path)
        
        # Создаём WebDriver
        driver = webdriver.Chrome(service=service, options=options)
        
        # Добавляем скрипт для скрытия webdriver
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
            '''
        })
        
        print('[+] Chrome WebDriver успешно создан с webdriver-manager')
        return driver
        
    except Exception as e:
        print(f'[!] Ошибка при создании Chrome WebDriver с webdriver-manager: {e}')
        return None

def get_random_user_agent():
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/117.0.0.0 Safari/537.36'
    ]
    return random.choice(user_agents)

def random_sleep(min_seconds=0.2, max_seconds=0.8):
    time.sleep(random.uniform(min_seconds, max_seconds))

def get_products_links(item_name='тубус для удочек'):
    driver = None
    max_retries = 3
    
    # Проверяем версию Chrome
    chrome_version = get_chrome_version()
    if chrome_version:
        print(f'[INFO] Используется Chrome версии: {chrome_version}')
    
    for attempt in range(max_retries):
        try:
            print(f'[INFO] Запускаю парсер... (попытка {attempt + 1}/{max_retries})')
            
            # Сначала пробуем webdriver-manager
            if attempt == 0:
                driver = create_chrome_driver_with_webdriver_manager()
                if driver is None:
                    raise Exception("Не удалось создать WebDriver с webdriver-manager")
            else:
                # Fallback на undetected_chromedriver
                print('[INFO] Пробую undetected_chromedriver...')
                options = uc.ChromeOptions()
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--disable-gpu')
                options.add_argument('--disable-extensions')
                options.add_argument('--disable-popup-blocking')
                options.add_argument('--disable-blink-features=AutomationControlled')
                options.add_argument('--disable-web-security')
                options.add_argument('--disable-features=VizDisplayCompositor')
                options.add_argument(f'user-agent={get_random_user_agent()}')
                
                driver = uc.Chrome(options=options)
                driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
                    'source': '''
                        Object.defineProperty(navigator, 'webdriver', {
                            get: () => undefined
                        })
                    '''
                })
            
            driver.implicitly_wait(10)
            wait = WebDriverWait(driver, 10)

            print('[INFO] Открываю Ozon...')
            driver.get(url='https://ozon.ru')
            random_sleep(2, 3)

            print('[INFO] Ищу поисковую строку...')
            
            # Пробуем разные селекторы для поисковой строки
            search_selectors = [
                'input[placeholder="Искать на Ozon"][type="text"][name="text"]',
                'input[placeholder="Искать на Ozon"]',
                'input[name="text"][placeholder="Искать на Ozon"]',
                'input.tsBody500Medium[placeholder="Искать на Ozon"]',
                'input.rn1_29.tsBody500Medium[placeholder="Искать на Ozon"]',
                'input[type="text"][name="text"]',
                '#stickyHeader > div > div.uw_h6a > div > div.t1r_31.search-bar-wrapper.rt2_31 > form > div > div.r3t_31 > input'
            ]
            
            find_input = None
            for selector in search_selectors:
                try:
                    print(f'[INFO] Пробую селектор: {selector}')
                    find_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    if find_input and find_input.is_displayed() and find_input.is_enabled():
                        print(f'[+] Найдена поисковая строка по селектору: {selector}')
                        break
                except TimeoutException:
                    print(f'[-] Селектор не найден: {selector}')
                    continue
            
            if not find_input:
                raise Exception('Не удалось найти поисковую строку на странице')
            
            # Очищаем поле и фокусируемся на нём
            find_input.clear()
            find_input.click()
            random_sleep(0.5, 1)
            
            print(f'[INFO] Ввожу поисковый запрос: "{item_name}"')
            
            # Имитируем человеческий ввод с более естественными задержками
            for i, char in enumerate(item_name):
                find_input.send_keys(char)
                # Увеличиваем задержку между символами для более естественного ввода
                if i % 3 == 0:  # Каждый третий символ - большая пауза
                    random_sleep(0.1, 0.2)
                else:
                    random_sleep(0.03, 0.08)
            
            # Проверяем, что текст введён правильно
            input_value = find_input.get_attribute('value')
            print(f'[INFO] Введённый текст: "{input_value}"')
            
            if input_value != item_name:
                print(f'[!] Предупреждение: введённый текст не совпадает с ожидаемым')
                print(f'[!] Ожидалось: "{item_name}", получено: "{input_value}"')
            
            random_sleep(0.5, 1.0)
            find_input.send_keys(Keys.ENTER)
            print('[INFO] Отправлен поисковый запрос')
            random_sleep(2, 3)

            # Добавляем параметры сортировки по цене и наличию
            current_url = f'{driver.current_url}&sorting=price_asc&availability=in_stock'
            print(f'[INFO] Перехожу по URL: {current_url}')
            driver.get(url=current_url)
            random_sleep(1, 2)

            # Сохраняем HTML страницы для отладки
            with open('search_page.html', 'w', encoding='utf-8') as f:
                f.write(driver.page_source)
            print('[INFO] Сохранил HTML страницы поиска')

            selectors = [
                'a[href*="/product/"]',
                '.tile-clickable-element',
                'a.tile-clickable-element',
                '[data-widget="searchResultsV2Item"] a',
                '.tsBody500Medium'
            ]
            products_urls = []
            for selector in selectors:
                print(f'[INFO] Пробую селектор: {selector}')
                find_links = driver.find_elements(By.CSS_SELECTOR, selector)
                if find_links:
                    print(f'[+] Найдено {len(find_links)} элементов по селектору {selector}')
                    products_urls = list(set([f'{link.get_attribute("href")} ' for link in find_links if link.get_attribute("href")]))
                    if products_urls:
                        break
                random_sleep(0.2, 0.5)
            if not products_urls:
                print('[!] Не удалось найти товары')
                return
            # Оставляем только 10 самых дешёвых
            print(f'[INFO] Оставляю только 10 самых дешёвых товаров из {len(products_urls)} найденных')
            products_urls = products_urls[:10]
            print(f'[+] Найдено {len(products_urls)} товаров!')

            products_urls_dict = {k: v for k, v in enumerate(products_urls)}
            with open('products_urls_dict.json', 'w', encoding='utf-8') as file:
                json.dump(products_urls_dict, file, indent=4, ensure_ascii=False)

            products_data = []
            for i, url in enumerate(products_urls, 1):
                try:
                    data = collect_product_info(driver, url)
                    if data:
                        print(f'[+] Собрал данные товара {i}/{len(products_urls)} (ID: {data.get("product_id")})')
                        products_data.append(data)
                    random_sleep(0.5, 1)
                except Exception as e:
                    print(f'[!] Ошибка при сборе данных товара {i}: {str(e)}')
                    random_sleep(1, 2)
                    continue
                with open('PRODUCTS_DATA.json', 'w', encoding='utf-8') as file:
                    json.dump(products_data, file, indent=4, ensure_ascii=False)
            
            # Если дошли до сюда, значит всё прошло успешно
            break
            
        except WebDriverException as e:
            error_msg = str(e)
            print(f'[!] Ошибка WebDriver: {error_msg}')
            
            # Проверяем, связана ли ошибка с версией ChromeDriver
            if 'version' in error_msg.lower() or 'chrome' in error_msg.lower():
                print('[!] Обнаружена проблема с версией ChromeDriver')
                if attempt < max_retries - 1:
                    print('[INFO] Пытаюсь обновить ChromeDriver...')
                    if update_chromedriver():
                        print('[INFO] Перезапускаю парсер с обновлённым ChromeDriver...')
                        continue
                    else:
                        print('[!] Не удалось обновить ChromeDriver')
                else:
                    print('[!] Исчерпаны все попытки обновления ChromeDriver')
            else:
                print(f'[!] Неизвестная ошибка WebDriver: {error_msg}')
                if attempt < max_retries - 1:
                    print('[INFO] Повторяю попытку...')
                    time.sleep(2)
                    continue
                else:
                    print('[!] Исчерпаны все попытки')
                    
        except Exception as e:
            print(f'[!] Общая ошибка парсинга: {str(e)}')
            if attempt < max_retries - 1:
                print('[INFO] Повторяю попытку...')
                time.sleep(2)
                continue
            else:
                print('[!] Исчерпаны все попытки')
        finally:
            if driver:
                try:
                    driver.close()
                    driver.quit()
                except:
                    pass
                driver = None

def main():
    # Очищаем файлы перед началом работы
    with open('products_urls_dict.json', 'w', encoding='utf-8') as f:
        json.dump({}, f, ensure_ascii=False, indent=4)
    
    with open('PRODUCTS_DATA.json', 'w', encoding='utf-8') as f:
        json.dump([], f, ensure_ascii=False, indent=4)
    
    # Запоминаем время начала
    start_time = time.time()
    item_name = 'тубус для удочек'
    
    try:
        # Получаем URL товаров
        print("Начинаем сбор URL товаров...")
        get_products_links(item_name=item_name)
        print("Сбор ссылок завершён.")
    finally:
        # Сохраняем время выполнения
        end_time = time.time()
        save_parsing_time(start_time, end_time, item_name)

if __name__ == '__main__':
    main()
