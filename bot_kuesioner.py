import pandas as pd
import time
import random # <--- Tambahan Wajib
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# --- KONFIGURASI ---
EXCEL_FILE = 'data_kuesioner.xlsx'
FORM_URL = 'https://forms.gle/LKTq3zMQs3pjkZuM8' # konfig form dummy
# FORM_URL = 'https://forms.gle/BDoPxhA5QaxYA8qp6'

# Mapping Jawaban Pertanyaan (1-5) -> Index Radio Button (0-4)
mapping_soal = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}

# Mapping Jenis Kelamin
mapping_gender = {1: 0, 2: 1} 
# -------------------

# Baca file Excel
print("Membaca file Excel...")
try:
    df = pd.read_excel(EXCEL_FILE)
except Exception as e:
    print(f"Error baca excel: {e}")
    exit()

# Setup Browser
options = webdriver.ChromeOptions()
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

print(f"Total data antrian: {len(df)}")

# Loop setiap baris data (ID), mulai dari data ke-2 (skip index 0)
for index, row in df.iloc[1:].iterrows():
    print(f"\n>>> MENGISI RESPONDEN ID: {row['ID']} <<<")
    driver.get(FORM_URL)
    time.sleep(random.uniform(3, 5)) 

    # ==========================================
    # FASE 1: HALAMAN INTRO
    # ==========================================
    try:
        driver.find_element(By.XPATH, "//span[text()='Berikutnya' or text()='Next']").click()
        time.sleep(random.uniform(2, 4)) # Jeda acak
    except:
        pass 

    # ==========================================
    # FASE 2: ISI DATA PROFIL
    # ==========================================
    try:
        print("   Mengisi Data Profil...")
        
        # 1. ISI JENIS KELAMIN
        val_gender = row['Jenis_Kelamin'] 
        radios_gender = driver.find_elements(By.CSS_SELECTOR, 'div[role="radio"]')
        
        if radios_gender and pd.notnull(val_gender):
            idx_gender = mapping_gender.get(int(val_gender))
            if idx_gender is not None and idx_gender < len(radios_gender):
                radios_gender[idx_gender].click()
                time.sleep(random.uniform(0.5, 1.5))
        
        # 2. ISI TEXT INPUT
        inputs = driver.find_elements(By.CSS_SELECTOR, 'input[type="text"]')
        
        if len(inputs) >= 3:
            # Input 1: Umur
            if pd.notnull(row['Umur']):
                inputs[0].send_keys(str(int(row['Umur'])))
                time.sleep(random.uniform(0.5, 1.0)) 
            
            # Input 2: Lokasi Perusahaan
            if pd.notnull(row['Lokasi_Perusahaan']):
                inputs[1].send_keys(str(row['Lokasi_Perusahaan']))
                time.sleep(random.uniform(0.5, 1.0))

            # Input 3: Lama Bekerja
            if pd.notnull(row['Lama_Bekerja']):
                inputs[2].send_keys(str(row['Lama_Bekerja']))
                time.sleep(random.uniform(0.5, 1.0))
        
        # Lanjut ke Halaman Pertanyaan
        time.sleep(random.uniform(1, 2))
        driver.find_element(By.XPATH, "//span[text()='Berikutnya' or text()='Next']").click()
        time.sleep(random.uniform(3, 5)) # Loading page baru

    except Exception as e:
        print(f"   [!] Error di Profil: {e}. Mencoba lanjut...")

    # ==========================================
    # FASE 3: ISI JAWABAN PERTANYAAN (Q1 - Q60)
    # ==========================================
    
    current_excel_col = 5 
    cols = df.columns
    page_counter = 1
    
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.uniform(1, 2))
        
        all_items = driver.find_elements(By.CSS_SELECTOR, 'div[role="listitem"]')
        questions_on_page = []
        for item in all_items:
            if len(item.find_elements(By.CSS_SELECTOR, 'div[role="radio"]')) > 0:
                questions_on_page.append(item)
        
        for i in range(len(questions_on_page)):
            if current_excel_col >= len(cols): break

            col_name = cols[current_excel_col]
            val = row[col_name]
            
            if pd.notnull(val) and isinstance(val, (int, float)):
                val = int(val)
                if val in mapping_soal:
                    try:
                        q_el = questions_on_page[i]
                        opts = q_el.find_elements(By.CSS_SELECTOR, 'div[role="radio"]')
                        idx = mapping_soal[val]
                        if idx < len(opts):
                            driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", opts[idx])
                            driver.execute_script("arguments[0].click();", opts[idx])
                            time.sleep(random.uniform(0.3, 0.8)) # Jeda antar soal
                    except:
                        pass
            
            current_excel_col += 1

        # Cek tombol Submit atau Next
        try:
            submit_btn = driver.find_elements(By.XPATH, "//span[text()='Kirim' or text()='Submit']")
            if len(submit_btn) > 0 and submit_btn[0].is_displayed():
                print("   Mengirim Data...")
                time.sleep(random.uniform(1, 3))
                submit_btn[0].click()
                
                # --- COOLDOWN PENTING DISINI ---
                print("   Cooldown sebentar...")
                time.sleep(random.uniform(5, 8)) 
                break 
            
            next_btn = driver.find_elements(By.XPATH, "//span[text()='Berikutnya' or text()='Next']")
            if len(next_btn) > 0 and next_btn[0].is_displayed():
                next_btn[0].click()
                time.sleep(random.uniform(3, 5)) 
                page_counter += 1
            else:
                break 
                
        except:
            break

print("\nSELESAI ISI FORM! Semua data berhasil diinput.")
driver.quit()