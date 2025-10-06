import time
import random
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import json
import undetected_chromedriver as uc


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


def page_down(driver):
    for _ in range(3):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        random_sleep(1, 2)


def collect_product_info(driver, url=''):
    try:
        driver.switch_to.new_window('tab')
        random_sleep(0.1, 0.15)
        
        print(f'[INFO] Открываю страницу товара: {url}')
        driver.get(url=url)
        random_sleep(0.15, 0.2)

        wait = WebDriverWait(driver, 2)
        
        # Получаем ID товара
        try:
            product_id = wait.until(
                EC.presence_of_element_located((By.XPATH, '//div[contains(text(), "Артикул: ")]'))
            ).text.split('Артикул: ')[1]
        except:
            product_id = url.split('/')[-1]

        # Получаем только цены
        try:
            price_element = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-widget="webPrice"]')))
            price_text = price_element.text.strip()
            prices = price_text.split('\n')
            
            if len(prices) >= 2:
                product_discount_price = prices[0]
                product_base_price = prices[1]
            else:
                product_base_price = prices[0]
                product_discount_price = None
        except:
            product_base_price = None
            product_discount_price = None

        product_data = {
            'product_id': product_id,
            'product_base_price': product_base_price,
            'product_discount_price': product_discount_price,
            'product_url': url
        }

        driver.close()
        driver.switch_to.window(driver.window_handles[0])

        return product_data

    except Exception as e:
        print(f'[!] Ошибка при сборе информации о товаре: {str(e)}')
        if driver:
            try:
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
            except:
                pass
        return None


async def get_products_links(item_name='тубус для удочек'):
    try:
        options = uc.ChromeOptions()
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-popup-blocking')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument(f'user-agent={get_random_user_agent()}')
        
        driver = uc.Chrome(options=options)
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
            '''
        })
        
        driver.implicitly_wait(2)
        wait = WebDriverWait(driver, 2)

        print('[INFO] Открываю Ozon...')
        driver.get(url='https://ozon.ru')
        random_sleep(0.15, 0.2)

        print('[INFO] Ищу поисковую строку...')
        try:
            find_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[placeholder="Искать на Ozon"]')))
        except:
            try:
                find_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, 'input[type="search"]')))
            except:
                find_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-widget="searchBarInput"]')))

        find_input.clear()
        random_sleep(0.1, 0.15)
        
        print(f'[INFO] Ввожу поисковый запрос: {item_name}')
        driver.execute_script("arguments[0].value = arguments[1];", find_input, item_name)
        random_sleep(0.1, 0.15)
        
        find_input.send_keys(Keys.ENTER)
        random_sleep(0.15, 0.2)

        # Добавляем параметры сортировки и фильтры сразу в URL
        current_url = f'{driver.current_url}&sorting=price_asc&availability=in_stock'
        print(f'[INFO] Перехожу по URL с фильтрами: {current_url}')
        driver.get(url=current_url)
        random_sleep(0.15, 0.2)

        print('[INFO] Собираю ссылки на товары...')
        try:
            # Создаем список для хранения данных о товарах
            products_data = []
            
            # Получаем только первые 5 элементов
            product_elements = driver.find_elements(By.CSS_SELECTOR, '[data-widget="searchResultsV2Item"]')[:5]
            
            # Собираем информацию о каждом товаре
            for i, element in enumerate(product_elements, 1):
                try:
                    # Получаем цену
                    price_element = element.find_element(By.CSS_SELECTOR, '[data-widget="webPrice"]')
                    price_text = price_element.text.strip()
                    price = int(''.join(filter(str.isdigit, price_text)))
                    
                    # Получаем ссылку
                    link = element.find_element(By.CSS_SELECTOR, 'a').get_attribute('href')
                    if link and '/product/' in link:
                        # Получаем ID из ссылки
                        product_id = link.split('/')[-1]
                        
                        # Собираем данные о товаре
                        product_data = {
                            'product_id': product_id,
                            'product_url': link,
                            'product_base_price': price_text.split('\n')[0] if '\n' in price_text else price_text,
                            'product_discount_price': price_text.split('\n')[1] if '\n' in price_text else None
                        }
                        
                        products_data.append(product_data)
                        print(f'[+] Собрал данные товара {i}/5 (ID: {product_id}, цена: {price} руб.)')
                        
                        # Сохраняем данные после каждого товара
                        with open('PRODUCTS_DATA.json', 'w', encoding='utf-8') as file:
                            json.dump(products_data, file, indent=4, ensure_ascii=False)
                except Exception as e:
                    print(f'[!] Ошибка при сборе данных товара {i}: {str(e)}')
                    continue

            print(f'[+] Собрано {len(products_data)} самых дешевых товаров!')

        except Exception as e:
            print(f'[!] Ошибка при поиске товаров: {str(e)}')
            print('[INFO] Текущий URL:', driver.current_url)
            print('[INFO] Заголовок страницы:', driver.title)

    except Exception as e:
        print(f'[!] Произошла ошибка: {str(e)}')
    finally:
        try:
            driver.close()
            driver.quit()
        except:
            pass
