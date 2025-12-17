import re
import sys
from collections import defaultdict

# --- Konfigurasi ---
WORD_LENGTH = 5
# Ganti 'words.txt' dengan path ke file daftar kata 5 huruf Anda.
# Anda bisa cari di Google "5 letter word list txt"
# atau gunakan daftar kata dari sistem Anda (misal di Linux/Mac: /usr/share/dict/words)
WORD_LIST_FILE = "words.txt"

# --- Kode Warna ---
HIJAU = 'g'  # Green (g)
KUNING = 'y' # Yellow (y)
ABU = 'x'    # Gray/Black (x)


def load_words(filename):
    """Memuat dan memfilter daftar kata dari file."""
    try:
        with open(filename, 'r') as f:
            words = [
                word.strip().lower()
                for word in f
                if len(word.strip()) == WORD_LENGTH and word.strip().isalpha()
            ]
        
        if not words:
            print(f"Error: Tidak ada kata dengan {WORD_LENGTH} huruf ditemukan di {filename}.")
            sys.exit(1)
            
        # Menggunakan set untuk performa filter duplikat yang cepat, lalu kembali ke list
        return sorted(list(set(words)))
    except FileNotFoundError:
        print(f"Error: File daftar kata '{filename}' tidak ditemukan.")
        print("Pastikan Anda memiliki file tersebut di direktori yang sama,")
        print("atau ubah variabel WORD_LIST_FILE di dalam script.")
        sys.exit(1)
    except Exception as e:
        print(f"Error saat memuat file: {e}")
        sys.exit(1)


def get_user_input():
    """Mendapatkan tebakan dan umpan balik dari pengguna."""
    while True:
        guess = input(f"\nMasukkan tebakan Anda ({WORD_LENGTH} huruf): ").lower().strip()
        if len(guess) == WORD_LENGTH and guess.isalpha():
            break
        print(f"Input tidak valid. Masukkan {WORD_LENGTH} huruf saja.")

    while True:
        feedback = input(f"Masukkan hasil (g=hijau, y=kuning, x=abu): ").lower().strip()
        if len(feedback) == WORD_LENGTH and all(c in [HIJAU, KUNING, ABU] for c in feedback):
            break
        print(f"Input tidak valid. Masukkan {WORD_LENGTH} karakter (g, y, atau x).")
        
    return guess, feedback


def filter_words(possible_words, guess, feedback, absent_letters, letter_counts):
    """
    Memfilter daftar kata berdasarkan logika Wordle.
    
    Ini menggunakan 4+1 level filter:
    1. Regex (Hijau): Mencocokkan huruf di posisi yang benar.
    2. Absent (Abu-abu): Membuang kata yang mengandung huruf abu-abu.
    3. Present (Kuning): Memastikan kata mengandung semua huruf kuning/hijau.
    4. Wrong Position (Kuning): Membuang kata jika huruf kuning ada di posisi yang salah.
    5. Count (Duplikat): Memastikan kata memiliki jumlah huruf yang tepat.
    """
    
    # --- Inisialisasi Filter untuk putaran ini ---
    
    # 1. Regex untuk huruf HIJAU (posisi pasti)
    regex_pattern = list('.' * WORD_LENGTH)
    
    # 3. Set untuk huruf KUNING/HIJAU (harus ada)
    present_letters = set()
    
    # 4. Map untuk KUNING (posisi yang salah)
    wrong_positions = defaultdict(set)
    
    # 5. Penghitungan huruf minimum (untuk duplikat)
    current_guess_counts = defaultdict(int)

    # --- Membangun Filter ---
    
    # Langkah A: Kumpulkan semua info Hijau
    for i in range(WORD_LENGTH):
        letter = guess[i]
        if feedback[i] == HIJAU:
            regex_pattern[i] = letter
            present_letters.add(letter)
            current_guess_counts[letter] += 1

    # Langkah B: Kumpulkan info Kuning & Abu-abu
    for i in range(WORD_LENGTH):
        letter = guess[i]
        color = feedback[i]
        
        if color == KUNING:
            present_letters.add(letter)
            wrong_positions[letter].add(i)
            current_guess_counts[letter] += 1
            
        elif color == ABU:
            # PENTING: Hanya tambahkan ke 'absent' jika huruf ini
            # TIDAK muncul sebagai hijau/kuning di *tempat lain* dalam tebakan ini.
            # Contoh: Tebakan 'SPEED' dengan hasil 'xyygy'
            # 'e' pertama (abu-abu) tidak boleh masuk absent_letters,
            # karena 'e' kedua dan ketiga adalah kuning/hijau.
            is_present_elsewhere = False
            for j in range(WORD_LENGTH):
                if guess[j] == letter and feedback[j] in (HIJAU, KUNING):
                    is_present_elsewhere = True
                    break
            
            if not is_present_elsewhere:
                absent_letters.add(letter)

    # Langkah C: Update jumlah minimum huruf secara global
    # Ini menangani kasus duplikat (misal: 'SPEED' punya 2 'E' (kuning/hijau))
    # Artinya, kata jawaban *pasti* punya minimal 2 'E'.
    for letter, count in current_guess_counts.items():
        if count > letter_counts[letter]:
            letter_counts[letter] = count


    # --- Menerapkan Filter ---
    
    final_regex = re.compile("".join(regex_pattern))
    new_possible_words = []

    for word in possible_words:
        # 1. Filter Regex (Hijau)
        if not final_regex.match(word):
            continue
            
        # 2. Filter Abu-abu (Absent)
        # Jika ada huruf abu-abu di dalam kata, buang.
        # Kecuali jika huruf itu *juga* harus ada (kasus duplikat yg membingungkan)
        # Cth: Tebakan 'ERROR', hasil 'xyxgx', target 'REBUT'.
        # 'r' pertama abu-abu, tapi 'r' kedua kuning. 'r' TIDAK masuk absent_letters.
        if any(char in absent_letters and char not in present_letters for char in word):
            continue

        # 3. Filter Kuning/Hijau (Present)
        if not all(char in word for char in present_letters):
            continue

        # 4. Filter Kuning (Wrong Position)
        skip_word = False
        for letter, positions in wrong_positions.items():
            for pos in positions:
                if word[pos] == letter:
                    skip_word = True
                    break
            if skip_word:
                break
        if skip_word:
            continue
            
        # 5. Filter Jumlah (Duplikat)
        skip_word = False
        for letter, min_count in letter_counts.items():
            if word.count(letter) < min_count:
                skip_word = True
                break
        if skip_word:
            continue

        # Jika lolos semua filter:
        new_possible_words.append(word)

    return new_possible_words, absent_letters, letter_counts


def main():
    """Fungsi utama untuk menjalankan solver."""
    all_words = load_words(WORD_LIST_FILE)
    possible_words = all_words
    
    # Info yang disimpan di semua putaran
    absent_letters = set()
    letter_counts = defaultdict(int) # Untuk melacak jumlah huruf minimum
    
    turn = 1
    
    print("--- Selamat Datang di Wordle Solver ---")
    print(f"Total kata dimuat: {len(all_words)}")
    print("Gunakan 'g' (hijau), 'y' (kuning), 'x' (abu-abu)")
    print("Contoh tebakan: arise")
    print("Contoh hasil:   gyxxg")

    while True:
        print(f"\n--- Putaran {turn} ---")
        
        num_possible = len(possible_words)
        print(f"Ada {num_possible} kemungkinan kata.")
        
        if num_possible == 0:
            print("Tidak ada kata yang tersisa. Periksa kembali input hasil Anda.")
            break
        elif num_possible == 1:
            print(f"Kata yang benar adalah: {possible_words[0]}")
            break
        elif num_possible <= 20:
            print(f"Kemungkinan kata: {', '.join(possible_words)}")
        else:
            # Berikan tebakan terbaik (saran)
            # Logika sederhana: ambil kata pertama dari sisa daftar
            print(f"Contoh kemungkinan: {', '.join(possible_words[:10])}...")
            print(f"Saran tebakan: {possible_words[0]}")

        guess, feedback = get_user_input()

        if feedback == HIJAU * WORD_LENGTH:
            print(f"\nSelamat! Kata berhasil ditemukan: {guess}")
            break
            
        possible_words, absent_letters, letter_counts = filter_words(
            possible_words,
            guess,
            feedback,
            absent_letters,
            letter_counts
        )
        
        turn += 1

if __name__ == "__main__":
    main()
