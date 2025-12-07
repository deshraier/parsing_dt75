import requests
from bs4 import BeautifulSoup
import json
import time
from urllib.parse import urljoin

class DTPartsParser:
    def __init__(self):
        self.base_url = 'https://simferopol.resyrsagro.ru/'
        self.headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36'
            )
        }
        self.parts = []
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def search_parts(self, search_query='ДТ-75'):
        """Поиск запчастей по названию трактора"""
        try:
            # Используем встроенный поиск сайта
            search_url = (
                urljoin(self.base_url, '?searchword=') +
                search_query.replace(' ', '+')
            )
            
            print(f"Поиск по запросу: {search_query}")
            print(f"URL: {search_url}")
            
            response = self.session.get(search_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Ищем результаты поиска
            products = soup.find_all('div', class_='product-item')
            
            if not products:
                # Альтернативный селектор
                products = soup.find_all('li', class_='product')
            
            if not products:
                # Еще один вариант
                products = soup.find_all('div', {'data-product-id': True})
            
            print(f"Найдено товаров: {len(products)}")
            
            for product in products:
                part_info = self.extract_product_info(product)
                if part_info:
                    self.parts.append(part_info)
                    print(f"  - {part_info['name']}: {part_info['price']}")
            
            return self.parts
        
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при запросе: {e}")
            return []
    
    def extract_product_info(self, product_element):
        """Извлечение информации о товаре из HTML элемента"""
        try:
            info = {}
            
            # Название товара
            name_elem = product_element.find(
                'div', class_='product-name'
            )
            if not name_elem:
                name_elem = product_element.find('h2')
            if not name_elem:
                name_elem = product_element.find('a')
            
            if name_elem:
                info['name'] = name_elem.get_text(strip=True)
                # Ищем ссылку на товар
                link = product_element.find('a')
                if link:
                    info['url'] = urljoin(
                        self.base_url, link.get('href', '')
                    )
            else:
                return None
            
            # Цена
            price_elem = product_element.find(
                'div', class_='product-price'
            )
            if not price_elem:
                price_elem = product_element.find(
                    'span', class_='price'
                )
            
            if price_elem:
                info['price'] = price_elem.get_text(strip=True)
            else:
                info['price'] = 'Цена не указана'
            
            # Описание
            desc_elem = product_element.find(
                'p', class_='product_s_desc'
            )
            if desc_elem:
                info['description'] = (
                    desc_elem.get_text(strip=True)
                )
            else:
                info['description'] = ''
            
            return info
        
        except Exception as e:
            print(f"Ошибка при извлечении данных товара: {e}")
            return None
    
    def search_category(self, category_name='ДТ-75'):
        """Поиск по каталогу категорий"""
        try:
            response = self.session.get(self.base_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Ищем меню категорий
            menu_items = soup.find_all('a')
            
            print("Доступные категории:")
            for item in menu_items:
                text = item.get_text(strip=True)
                if 'ДТ' in text:
                    href = item.get('href', '')
                    print(f"  - {text}")
                    if 'katalog' in href:
                        category_url = urljoin(
                            self.base_url, href
                        )
                        self.parse_category(
                            category_url, text
                        )
        
        except Exception as e:
            print(f"Ошибка при поиске категорий: {e}")
    
    def parse_category(self, url, category_name):
        """Парсинг категории товаров"""
        try:
            print(f"\nПарсинг категории: {category_name}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            # Находим товары по классу 'product'
            products = soup.find_all(
                'div',
                class_=lambda x: x and 'product-wrap' in x
            )
            
            print(f"Найдено товаров в категории: {len(products)}")
            
            for product in products:
                part_info = self.extract_product_info(product)
                if part_info:
                    part_info['category'] = category_name
                    self.parts.append(part_info)
            
            time.sleep(1)  # Задержка между запросами
        
        except Exception as e:
            print(f"Ошибка при парсинге категории: {e}")
    
    def save_to_json(self, filename='dt75_parts.json'):
        """Сохранение результатов в JSON файл"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.parts, f, ensure_ascii=False, indent=2)
            print(f"\n✓ Данные сохранены в {filename}")
            print(f"  Всего товаров: {len(self.parts)}")
        except Exception as e:
            print(f"Ошибка при сохранении JSON: {e}")


def main():
    parser = DTPartsParser()
    
    # Попытка 1: Поиск по названию
    print("=" * 60)
    print("Выгрузка запчастей ДТ-75 с сайта resyrsagro.ru")
    print("=" * 60)
    
    parser.search_parts('ДТ-75')
    
    # Попытка 2: Прямой поиск через известную ссылку
    if not parser.parts:
        print("\nПрямой парсинг категории ДТ-75...")
        dt75_url = (
            'https://simferopol.resyrsagro.ru/katalog/'
            '7-zapchasti-k-traktoram/11-zapchasti-k-dt-75'
        )
        parser.parse_category(dt75_url, 'Запчасти к ДТ-75')
    
    # Попытка 3: Поиск по категориям
    if not parser.parts or len(parser.parts) < 5:
        parser.search_category('ДТ-75')
    
    # Сохраняем результаты
    if parser.parts:
        parser.save_to_json('dt75_parts.json')
        print("\nПримеры товаров:")
        for part in parser.parts[:5]:
            print(f"  - {part['name']}")
    else:
        print("\n⚠ Товаров не найдено. Попробуйте:")
        print("  1. Проверить доступность сайта")
        print("  2. Изменить параметры поиска")
        print("  3. Установить BeautifulSoup4: pip install beautifulsoup4")


if __name__ == '__main__':
    main()
