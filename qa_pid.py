from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import pandas as pd
import time
import re

FSN = "COMH64PYZU4ZZR79"
base_url = "https://www.flipkart.com/x/p/y?pid="+FSN

qa_data = []

def clean_text(text):
    """Clean and normalize text"""
    if not text:
        return ""
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

chrome_options = Options()
chrome_options.add_argument('--headless')
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')
chrome_options.add_argument('--disable-blink-features=AutomationControlled')
chrome_options.add_argument('user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

try:
    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(10)
    # First, load page 1 to determine total pages
    print("Loading first page to determine total pages...")
    driver.get(f"{base_url}&page=1")
    time.sleep(5)
    total_pages = 10  # Maximum pages to try
    
    for page in range(1, total_pages + 1):
        url = f"{base_url}&page={page}"
        try:
            driver.get(url)
            time.sleep(5)
            page_source = driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            qa_containers = soup.find_all('div', class_='MgWAuf')
            page_qa_count = 0
            
            for container in qa_containers:
                question_div = container.find('div', class_='yj2JPZ')
                if not question_div:
                    continue
                
                question_spans = question_div.find_all('span')
                question_text = clean_text(question_spans[1].get_text()) if len(question_spans) > 1 else None
                
                if not question_text:
                    continue
                
                # Extract answer
                answer_div = container.find('div', class_='oV41Te')
                answer_text = "No answer"
                
                if answer_div:
                    answer_spans = answer_div.find_all('span')
                    if len(answer_spans) > 1:
                        answer_text = clean_text(answer_spans[1].get_text())
                
                # Extract username
                username_span = container.find('span', class_='T1FPSZ')
                username = clean_text(username_span.get_text()) if username_span else "Anonymous"
                
                # Extract helpful count (upvotes - first Fp3hrV span)
                helpful_spans = container.find_all('span', class_='Fp3hrV')
                helpful_count = None
                if helpful_spans:
                    try:
                        helpful_count = int(helpful_spans[0].get_text())
                    except:
                        pass
                
                # Add to data
                qa_data.append({
                    "page": page,
                    "question": question_text,
                    "answer": answer_text,
                    "username": username,
                    "helpful_count": helpful_count
                })
                
                page_qa_count += 1
            
            print(f"\n✓ Extracted {page_qa_count} Q&A pairs from page {page}")
            
            # If no Q&As found on this page, we've reached the end
            if page_qa_count == 0:
                print(f"No more Q&As found. Stopping at page {page}.")
                break
            
            # Small delay between pages
            time.sleep(0.05)
        
        except Exception as e:
            print(f"✗ Error on page {page}: {e}")
            import traceback
            traceback.print_exc()
    
    # Close the browser
    driver.quit()
    print("\n✓ Browser closed")

except Exception as e:
    print(f"✗ Error initializing driver: {e}")
    print("\nMake sure ChromeDriver is installed:")
    print("  brew install chromedriver")
    print("or download from: https://chromedriver.chromium.org/")
    import traceback
    traceback.print_exc()

print(f"{'='*60}")
print(f"Total Q&A pairs collected: {len(qa_data)}")

if qa_data:
    df = pd.DataFrame(qa_data)
    # Save
    output_file = "flipkart_qa.csv"
    df.to_csv(output_file, index=False)
    print(f"\n✓ Saved to {output_file}")
else:
    print("✗ No Q&A pairs found!")

print("\nDone!")
