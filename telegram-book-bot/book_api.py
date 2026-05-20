"""
Модуль для работы с Open Library Search API
"""

import requests
import json
from typing import List, Dict, Optional


class OpenLibraryAPI:
    """Класс для взаимодействия с Open Library API"""

    BASE_URL = "http://openlibrary.org/search.json"

    def __init__(self):
        """Инициализация API клиента"""
        self.session = requests.Session()

    def search_books(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Поиск книг по запросу

        Args:
            query: Поисковый запрос (автор или название)
            limit: Максимальное количество результатов

        Returns:
            List[Dict]: Список найденных книг
        """
        try:
            # Формируем параметры запроса
            params = {
                'q': query,
                'limit': limit,
                'fields': 'key,title,author_name,first_publish_year,cover_i'
            }

            # Отправляем GET запрос к API
            response = self.session.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()  # Проверяем успешность запроса

            # Парсим JSON ответ
            data = response.json()

            # Извлекаем и форматируем результаты
            books = []
            for doc in data.get('docs', []):
                book = {
                    'title': doc.get('title', 'Название не указано'),
                    'authors': doc.get('author_name', ['Автор не указан']),
                    'year': doc.get('first_publish_year', 'Год не указан'),
                    'key': doc.get('key', ''),
                    'cover_id': doc.get('cover_i', None)
                }
                books.append(book)

            return books

        except requests.exceptions.Timeout:
            raise Exception("Превышено время ожидания ответа от API")
        except requests.exceptions.ConnectionError:
            raise Exception("Не удалось подключиться к API. Проверьте интернет-соединение")
        except requests.exceptions.HTTPError as e:
            raise Exception(f"Ошибка HTTP: {e}")
        except json.JSONDecodeError:
            raise Exception("Ошибка при обработке ответа от сервера")
        except Exception as e:
            raise Exception(f"Неизвестная ошибка: {e}")

    def get_cover_url(self, cover_id: Optional[int], size: str = 'S') -> Optional[str]:
        """
        Получение URL обложки книги

        Args:
            cover_id: ID обложки
            size: Размер (S, M, L)

        Returns:
            Optional[str]: URL обложки или None
        """
        if cover_id:
            size_map = {'S': 'small', 'M': 'medium', 'L': 'large'}
            return f"http://covers.openlibrary.org/b/id/{cover_id}-{size_map.get(size, 'small')}.jpg"
        return None

    def format_books_message(self, books: List[Dict], query: str) -> str:
        """
        Форматирование списка книг для отправки в Telegram

        Args:
            books: Список книг
            query: Поисковый запрос

        Returns:
            str: Отформатированное сообщение
        """
        if not books:
            return f"🔍 По запросу '{query}' книги не найдены.\nПопробуйте изменить поисковый запрос."

        message = f"📚 *Результаты поиска по запросу:* _{query}_\n\n"
        message += f"Найдено книг: {len(books)}\n\n"

        for i, book in enumerate(books, 1):
            # Форматируем авторов
            authors = ', '.join(book['authors'][:3])  # Показываем не более 3 авторов
            if len(book['authors']) > 3:
                authors += "..."

            message += f"*{i}. {book['title']}*\n"
            message += f"✍️ Автор(ы): {authors}\n"
            message += f"📅 Год: {book['year']}\n"

            # Добавляем ссылку на книгу если есть
            if book['key']:
                book_id = book['key'].replace('/works/', '')
                message += f"🔗 Подробнее: https://openlibrary.org/works/{book_id}\n"

            message += "\n"

        return message


# Функция для удобного использования
def search_books_by_title(title: str, limit: int = 5) -> List[Dict]:
    """
    Поиск книг по названию

    Args:
        title: Название книги
        limit: Количество результатов

    Returns:
        List[Dict]: Список книг
    """
    api = OpenLibraryAPI()
    return api.search_books(f'title:{title}', limit)


def search_books_by_author(author: str, limit: int = 5) -> List[Dict]:
    """
    Поиск книг по автору

    Args:
        author: Имя автора
        limit: Количество результатов

    Returns:
        List[Dict]: Список книг
    """
    api = OpenLibraryAPI()
    return api.search_books(f'author:{author}', limit)