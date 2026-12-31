
import time
import re
import logging
from urllib.parse import urljoin, urlparse

import requests
import pandas as pd
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
OUTPUT_FILE = "custom_scraped_dataset.csv"

HEADERS = {
    "User-Agent": "CodeAlphaEducationalScraper/1.0"
}

RATING_MAP = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5
}

logging.basicConfig(level=logging.INFO)

session = requests.Session()
session.headers.update(HEADERS)


def fetch_page(url):
    """Download a webpage with polite rate limiting."""
    time.sleep(1)

    try:
        response = session.get(url, timeout=20)
        response.raise_for_status()

        return BeautifulSoup(
            response.text,
            "html.parser"
        )

    except requests.RequestException as error:
        logging.error("Request failed: %s", error)
        return None


def get_category(product_url):
    """Extract category from product breadcrumbs."""
    soup = fetch_page(product_url)

    if soup is None:
        return None

    breadcrumbs = soup.select(
        "ul.breadcrumb li a"
    )

    if not breadcrumbs:
        return None

    # The last linked breadcrumb is the category.
    return breadcrumbs[-1].get_text(
        strip=True
    )


def extract_book(card, page_number, page_url):
    """Extract and validate one book record."""

    title_tag = card.select_one("h3 a")
    price_tag = card.select_one("p.price_color")
    rating_tag = card.select_one("p.star-rating")
    stock_tag = card.select_one(
        "p.instock.availability"
    )

    if not title_tag or not price_tag:
        return None

    title = title_tag.get(
        "title",
        title_tag.get_text(strip=True)
    )

    link = title_tag.get("href")

    if not link:
        return None

    product_url = urljoin(page_url, link)

    # Restrict requests to the intended website.
    if urlparse(product_url).hostname != "books.toscrape.com":
        return None

    price_text = price_tag.get_text(strip=True)

    price_match = re.search(
        r"(\d+(?:\.\d+)?)",
        price_text
    )

    if not price_match:
        return None

    price = float(price_match.group(1))

    rating = None

    if rating_tag:
        classes = rating_tag.get("class", [])

        for word, number in RATING_MAP.items():
            if word in classes:
                rating = number
                break

    availability = (
        stock_tag.get_text(" ", strip=True)
        if stock_tag
        else None
    )

    category = get_category(product_url)

    return {
        "book_title": title,
        "price_gbp": price,
        "rating": rating,
        "category": category,
        "availability": availability,
        "product_url": product_url,
        "page_number": page_number
    }


def scrape_books(max_pages=50):
    """Follow Next links across catalogue pages."""

    all_books = []
    current_url = BASE_URL
    visited_pages = set()

    page_number = 1

    while current_url and page_number <= max_pages:

        if current_url in visited_pages:
            break

        visited_pages.add(current_url)

        logging.info(
            "Scraping page %s",
            page_number
        )

        soup = fetch_page(current_url)

        if soup is None:
            break

        cards = soup.select("article.product_pod")

        if not cards:
            logging.warning(
                "No book cards found on %s",
                current_url
            )
            break

        for card in cards:
            try:
                book = extract_book(
                    card,
                    page_number,
                    current_url
                )

                if book:
                    all_books.append(book)

            except (ValueError, TypeError, AttributeError) as error:
                logging.warning(
                    "Skipping invalid book: %s",
                    error
                )

        next_button = soup.select_one(
            "li.next a"
        )

        if next_button and next_button.get("href"):
            next_url = urljoin(
                current_url,
                next_button["href"]
            )

            if urlparse(next_url).hostname != "books.toscrape.com":
                break

            current_url = next_url
        else:
            current_url = None

        page_number += 1

    return all_books


def clean_and_export(books):
    """Clean, validate, and export the dataset."""

    columns = [
        "book_title",
        "price_gbp",
        "rating",
        "category",
        "availability",
        "product_url",
        "page_number"
    ]

    df = pd.DataFrame(books, columns=columns)

    if df.empty:
        logging.warning("No data collected.")
        return

    text_columns = [
        "book_title",
        "category",
        "availability",
        "product_url"
    ]

    for column in text_columns:
        df[column] = (
            df[column]
            .astype("string")
            .str.strip()
        )

    df["price_gbp"] = pd.to_numeric(
        df["price_gbp"],
        errors="coerce"
    )

    df["rating"] = pd.to_numeric(
        df["rating"],
        errors="coerce"
    ).astype("Int64")

    df["page_number"] = pd.to_numeric(
        df["page_number"],
        errors="coerce"
    ).astype("Int64")

    # One row per unique product.
    df.drop_duplicates(
        subset=["product_url"],
        inplace=True
    )

    # Keep only records with valid analytical fields.
    df.dropna(
        subset=[
            "book_title",
            "price_gbp",
            "rating",
            "category"
        ],
        inplace=True
    )

    df = df[
        (df["price_gbp"] >= 0)
        & (df["rating"].between(1, 5))
    ]

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nDATASET SUMMARY")
    print("Total records:", len(df))
    print("Duplicate URLs:", df["product_url"].duplicated().sum())
    print("\nMissing values:")
    print(df.isnull().sum())
    print("\nData types:")
    print(df.dtypes)
    print("\nSample records:")
    print(df.head())

    print("\nSaved:", OUTPUT_FILE)


if __name__ == "__main__":
    books = scrape_books(max_pages=50)
    clean_and_export(books)
    session.close()