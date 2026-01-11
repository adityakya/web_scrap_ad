from curl_cffi import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import random
import re

# Base URL from your request
# base_url = "https://www.flipkart.com/apple-macbook-air-m2-16-gb-256-gb-ssd-macos-sequoia-mc7w4hn-a/product-reviews/itm2ea42dec44bca?pid=COMH64PYZU4ZZR79&lid=LSTCOMH64PYY4ZZR79AHLYXY&marketplace=FLIPKART"

# base_url =https://www.flipkart.com/x/product-reviews/y?pid=COMH64PYZU4ZZR79&marketplace=FLIPKART
FSN = "COMH64PYZU4ZZR79"
base_url =f"https://www.flipkart.com/x/product-reviews/y?pid={FSN}&marketplace=FLIPKART"

reviews_data = []

def clean_text(text):
    """Clean and normalize text"""
    if not text:
        return ""
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def extract_rating(container):
    """Extract rating from star images"""
    # Flipkart shows ratings in div with class MKiFS6 (with or without ojKpP6)
    # The rating number is directly in this div
    rating_div = container.find("div", class_=re.compile(r"MKiFS6"))
    if rating_div:
        # Get the text and try to extract the number
        text = rating_div.get_text(strip=True)
        # The first character should be the rating (1-5)
        match = re.search(r'([1-5])(?:\.\d+)?', text)
        if match:
            return float(match.group(1))
    
    return None

def extract_review_text(container):
    """Extract the main review text"""
    # Flipkart uses class G4PxIA for review containers
    review_div = container.find("div", class_="G4PxIA")
    if review_div:
        # Get all text from nested divs
        text = clean_text(review_div.get_text())
        # Remove common artifacts
        text = re.sub(r'READ MORE', '', text)
        text = re.sub(r'\s+', ' ', text).strip()
        if len(text) > 20:
            return text
    
    return None

def extract_review_title(container):
    """Extract review title/summary"""
    # Flipkart uses class qW2QI1 for review titles
    title_elem = container.find("p", class_="qW2QI1")
    if title_elem:
        return clean_text(title_elem.get_text())
    return None

for page in range(1, 11):  # Scrape 10 pages
    print(f"{'='*50}")
    url = f"{base_url}&page={page}"
    
    try:
        response = requests.get(url, impersonate="chrome110")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            
            all_rows = soup.find_all("div", class_="row")
            
            page_review_count = 0
            i = 0
            
            while i < len(all_rows):
                row = all_rows[i]
                
                # Check if this row has rating and title
                rating_elem = row.find("div", class_=re.compile(r"MKiFS6"))
                title_elem = row.find("p", class_="qW2QI1")
                
                # If we found a rating/title row
                if rating_elem or title_elem:
                    # Extract rating
                    rating = None
                    if rating_elem:
                        text = rating_elem.get_text(strip=True)
                        match = re.search(r'([1-5])(?:\.\d+)?', text)
                        if match:
                            rating = float(match.group(1))
                    
                    # Extract title
                    title = None
                    if title_elem:
                        title = clean_text(title_elem.get_text())
                    
                    # Look ahead for the review text in the next row(s)
                    review_text = None
                    j = i + 1
                    while j < len(all_rows) and j < i + 3:  # Check next 2 rows
                        next_row = all_rows[j]
                        review_div = next_row.find("div", class_="G4PxIA")
                        if review_div:
                            text = clean_text(review_div.get_text())
                            text = re.sub(r'READ MORE', '', text)
                            text = re.sub(r'\s+', ' ', text).strip()
                            if len(text) > 20:
                                review_text = text
                                break
                        j += 1
                    
                    # If we found review text, save it
                    if review_text:
                        full_review = f"{title}. {review_text}" if title else review_text
                        
                        reviews_data.append({
                            "page": page,
                            "rating": rating,
                            "review": full_review
                        })
                        
                        page_review_count += 1
                        print(f"  ✓ Review {page_review_count}: Rating={rating}, Length={len(full_review)}, Title='{title[:30] if title else 'None'}'")
                    
                    # Skip to after the review text
                    i = j + 1
                else:
                    i += 1
            
            print(f"\n✓ Extracted {page_review_count} reviews from page {page}")
            
        else:
            print(f"✗ Failed to fetch page {page} - Status: {response.status_code}")
        
        # Sleep to avoid rate limiting
        if page < 10:  # Don't sleep after last page
            sleep_time = random.uniform(2, 4)
            time.sleep(sleep_time)
    
    except Exception as e:
        print(f"✗ Error on page {page}: {e}")
        import traceback
        traceback.print_exc()
        break

# Save to CSV
print(f"\n{'='*50}")

if reviews_data:
    df = pd.DataFrame(reviews_data)
    
    # Save
    output_file = "flipkart_reviews_rag.csv"
    df.to_csv(output_file, index=False)
    print(f"\n✓ Saved to {output_file}")
    
else:
    print("✗ No reviews found!")
    print("\nTroubleshooting tips:")
    print("1. Check if the URL is still valid")
    print("2. Flipkart might have changed their HTML structure")
    print("3. Try saving the HTML and inspecting manually")

print("\nDone!")