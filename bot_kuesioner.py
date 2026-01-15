import pandas as pd
import time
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
# Asumsiin aja kalo di Excel itu: 1 = Laki-laki, 2 = Perempuan
# Nah kalo udah di Form jadinya: Laki-laki = Index 0, Perempuan = Index 1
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

# Loop setiap baris data (ID)
for index, row in df.iterrows():
    print(f"\n>>> MENGISI RESPONDEN ID: {row['ID']} <<<")
    driver.get(FORM_URL)
    time.sleep(2) 

    # ==========================================
    # FASE 1: HALAMAN INTRO
    # ==========================================
    try:
        driver.find_element(By.XPATH, "//span[text()='Berikutnya' or text()='Next']").click()
        time.sleep(2)
    except:
        pass # Langsung halaman profil jika tidak ada halaman intro

    # ==========================================
    # FASE 2: ISI DATA PROFIL
    # ==========================================
    try:
        print("   Mengisi Data Profil...")
        
        # 1. ISI JENIS KELAMIN
        # Ambil nilai dari kolom 'Jenis_Kelamin'
        val_gender = row['Jenis_Kelamin'] 
        radios_gender = driver.find_elements(By.CSS_SELECTOR, 'div[role="radio"]')
        
        if radios_gender and pd.notnull(val_gender):
            # Convert ke integer biar aman
            idx_gender = mapping_gender.get(int(val_gender))
            if idx_gender is not None and idx_gender < len(radios_gender):
                radios_gender[idx_gender].click()
        
        # 2. ISI TEXT INPUT (Umur, Lokasi, Lama Bekerja)
        inputs = driver.find_elements(By.CSS_SELECTOR, 'input[type="text"]')
        
        if len(inputs) >= 3:
            # Input 1: Umur
            if pd.notnull(row['Umur']):
                inputs[0].send_keys(str(int(row['Umur']))) # Convert int biar gak ada koma
            
            # Input 2: Lokasi Perusahaan
            if pd.notnull(row['Lokasi_Perusahaan']):
                inputs[1].send_keys(str(row['Lokasi_Perusahaan']))

            # Input 3: Lama Bekerja
            if pd.notnull(row['Lama_Bekerja']):
                inputs[2].send_keys(str(row['Lama_Bekerja']))
        
        # Lanjut ke Halaman Pertanyaan
        driver.find_element(By.XPATH, "//span[text()='Berikutnya' or text()='Next']").click()
        time.sleep(3)

    except Exception as e:
        print(f"   [!] Error di Profil: {e}. Mencoba lanjut...")

    # ==========================================
    # FASE 3: ISI JAWABAN PERTANYAAN (Q1 - Q60)
    # ==========================================
    
    # Q1 ITU ADA DI INDEX KE-5. JADI MULAI DARI SITU
    current_excel_col = 5 
    cols = df.columns
    
    page_counter = 1
    
    while True:
        # Scroll & Init halaman
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1)
        
        # Cari pertanyaan di halaman ini
        all_items = driver.find_elements(By.CSS_SELECTOR, 'div[role="listitem"]')
        questions_on_page = []
        for item in all_items:
            # Ambil yang ada radio buttonnya aja
            if len(item.find_elements(By.CSS_SELECTOR, 'div[role="radio"]')) > 0:
                questions_on_page.append(item)
        
        # Isi loop pertanyaan di halaman ini
        for i in range(len(questions_on_page)):
            # Cek dulu kalau kolom excel udah abis
            if current_excel_col >= len(cols): break

            # Ambil jawaban dari kolom Q... di excel
            col_name = cols[current_excel_col]
            val = row[col_name]
            
            # Isi jawaban
            if pd.notnull(val) and isinstance(val, (int, float)):
                val = int(val)
                if val in mapping_soal:
                    try:
                        q_el = questions_on_page[i]
                        opts = q_el.find_elements(By.CSS_SELECTOR, 'div[role="radio"]')
                        idx = mapping_soal[val]
                        if idx < len(opts):
                            driver.execute_script("arguments[0].click();", opts[idx])
                    except:
                        pass
            
            # Geser ke kolom Q berikutnya (Q1 -> Q2 -> Q3 ...)
            current_excel_col += 1

        # Cek tombol Submit atau Next
        try:
            submit_btn = driver.find_elements(By.XPATH, "//span[text()='Kirim' or text()='Submit']")
            if len(submit_btn) > 0 and submit_btn[0].is_displayed():
                print("   Mengirim Data...")
                submit_btn[0].click()
                time.sleep(2)
                break # Pindah ke Responden Selanjutnya
            
            next_btn = driver.find_elements(By.XPATH, "//span[text()='Berikutnya' or text()='Next']")
            if len(next_btn) > 0 and next_btn[0].is_displayed():
                next_btn[0].click()
                time.sleep(3) # Loading halaman baru
                page_counter += 1
            else:
                break # kalo gak ada tombol next/submit, yaudah keluar aja
                
        except:
            break

print("\nSELESAI ISI FORM! Semua data berhasil diinput.")
driver.quit()