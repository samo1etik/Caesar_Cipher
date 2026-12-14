from __future__ import annotations

from datetime import datetime
from pathlib import Path
import re

SONUMID_DIR = Path("sonumid")

COMMON_WORDS: set[str] = {
    word.strip().lower()
    for word in Path(__file__).with_name("common_words.txt")
    .read_text(encoding="utf-8")
    .splitlines()
    if word.strip()
}


def ensure_sonumid_dir() -> Path:
    """Loob 'sonumid' alamkausta, kui seda veel ei eksisteeri."""
    SONUMID_DIR.mkdir(parents=True, exist_ok=True)
    return SONUMID_DIR


def caesar_shift(text: str, shift: int) -> str:
    """
    Šifreerib või dešifreerib teksti Caesari šifri abil (A-Z / a-z).
    Muud märgid (tühikud, numbrid, kirjavahemärgid, täpitähed) jäävad muutmata.
    """
    normalized_shift = shift % 26
    result: list[str] = []

    for ch in text:
        if "A" <= ch <= "Z":
            base = ord("A")
            result.append(chr(base + (ord(ch) - base + normalized_shift) % 26))
        elif "a" <= ch <= "z":
            base = ord("a")
            result.append(chr(base + (ord(ch) - base + normalized_shift) % 26))
        else:
            result.append(ch)

    return "".join(result)


def encrypt_caesar(plaintext: str, shift: int) -> str:
    """Šifreerib teksti nihkega 1..25."""
    return caesar_shift(plaintext, shift)


def decrypt_caesar(ciphertext: str, shift: int) -> str:
    """Dešifreerib teksti nihkega 1..25."""
    return caesar_shift(ciphertext, -shift)


def prompt_shift() -> int:
    """Küsib ja valideerib nihke väärtuse vahemikus 1..25."""
    while True:
        raw = input("Sisesta nihe (1-25): ").strip()
        if raw.isdigit():
            value = int(raw)
            if 1 <= value <= 25:
                return value
        print("Viga: nihe peab olema täisarv vahemikus 1 kuni 25.")


def list_sonumid_files() -> list[Path]:
    """Tagastab sorteeritud nimekirja .txt failidest 'sonumid/' kaustas."""
    folder = ensure_sonumid_dir()
    return sorted(
        [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".txt"],
        key=lambda p: p.name.lower(),
    )


def choose_file_from_list(files: list[Path], title: str) -> Path | None:
    """Kuvab nummerdatud failinimekirja ja laseb kasutajal valida numbri järgi."""
    if not files:
        print("Kaustas 'sonumid/' ei leidu ühtegi .txt faili.")
        return None

    print(f"\n--- {title} ---")
    for idx, file_path in enumerate(files, start=1):
        print(f"  {idx}) {file_path.name}")
    print("  0) Tühista / vali muu viis")

    while True:
        choice = input(f"Vali fail (0-{len(files)}): ").strip()
        if choice.isdigit():
            num = int(choice)
            if num == 0:
                return None
            if 1 <= num <= len(files):
                return files[num - 1]
        print(f"Viga: sisesta number vahemikus 0 kuni {len(files)}.")


def read_text_file(path: Path) -> str | None:
    """Loeb tekstifaili sisu turvaliselt."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"Viga faili lugemisel ({path}): {exc}")
        return None


def input_message_or_file(prompt_label: str) -> str | None:
    """Võimaldab sisestada teksti käsitsi või lugeda failist."""
    while True:
        print(f"\nKuidas soovid {prompt_label} anda?")
        print("  1) Sisesta käsitsi terminalis")
        print("  2) Vali fail kaustast 'sonumid/'")
        print("  3) Sisesta suvalise tekstifaili asukoht")
        print("  0) Tagasi peamenüüsse")

        choice = input("Valik (0-3): ").strip()
        if choice == "0":
            return None
        if choice == "1":
            text = input("Sisesta sõnum: ")
            if not text.strip():
                print("Hoiatus: sõnum on tühi.")
            return text
        if choice == "2":
            selected = choose_file_from_list(list_sonumid_files(), "Failid kaustas 'sonumid/'")
            if selected is not None:
                content = read_text_file(selected)
                if content is not None:
                    print(f"Loeti failist '{selected.name}': {content}")
                    return content
        elif choice == "3":
            raw_path = input("Sisesta failitee (nt tekst.txt või sonumid/test.txt): ").strip()
            path = Path(raw_path)
            if not path.is_file():
                print(f"Viga: faili '{path}' ei leitud.")
                continue
            content = read_text_file(path)
            if content is not None:
                print(f"Loeti failist '{path}': {content}")
                return content
        else:
            print("Viga: vigane valik.")


def save_encrypted_message(ciphertext: str) -> None:
    """Salvestab šifreeritud sõnumi '.txt' failina kausta 'sonumid/'."""
    folder = ensure_sonumid_dir()
    answer = input("Kas soovid šifreeritud sõnumi salvestada 'sonumid/' kausta? (j/e): ").strip().lower()
    if answer not in {"j", "jah", "y", "yes"}:
        return

    default_name = f"sonum_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    custom_name = input(f"Sisesta failinimi (ilma laiendita või .txt; Enter = '{default_name}'): ").strip()

    if not custom_name:
        filename = default_name
    else:
        safe_name = Path(custom_name).name
        if not safe_name.lower().endswith(".txt"):
            safe_name = f"{safe_name}.txt"
        filename = safe_name

    target_path = folder / filename
    try:
        target_path.write_text(ciphertext, encoding="utf-8")
        print(f"Salvestatud: {target_path}")
    except OSError as exc:
        print(f"Viga salvestamisel: {exc}")


def score_candidate(text: str) -> tuple[int, int]:
    """
    Hindab dekrüpteeritud teksti tõenäosust tuntud eesti ja inglise sõnade põhjal.
    Tagastab (tabamuste_arv, kogusõnade_arv).
    """
    tokens = re.findall(r"[a-zõäöüšž]+", text.lower())
    if not tokens:
        return (0, 0)
    hits = sum(1 for token in tokens if token in COMMON_WORDS)
    return (hits, len(tokens))


def workflow_encrypt() -> None:
    """1. inimene: sõnumi šifreerimine ja valikuline salvestamine."""
    print("\n=== 1) ŠIFREERI SÕNUM ===")
    plaintext = input_message_or_file("algse sõnumi")
    if plaintext is None:
        return

    shift = prompt_shift()
    ciphertext = encrypt_caesar(plaintext, shift)

    print("\n--- Tulemus ---")
    print(f"Nihe: {shift}")
    print(f"Šifreeritud sõnum: {ciphertext}")

    save_encrypted_message(ciphertext)


def workflow_decrypt() -> None:
    """1. inimene: sõnumi dešifreerimine võtmega (sh nimekiri 'sonumid/' kaustast)."""
    print("\n=== 2) DEŠIFREERI SÕNUM VÕTMEGA ===")
    files = list_sonumid_files()

    print("\nKuidas soovid šifreeritud sõnumi anda?")
    print("  1) Vali fail numbri järgi 'sonumid/' kaustast")
    print("  2) Sisesta šifreeritud sõnum käsitsi")
    print("  3) Vali muu tekstifail tee järgi")
    print("  0) Tagasi peamenüüsse")

    ciphertext: str | None = None
    while True:
        choice = input("Valik (0-3): ").strip()
        if choice == "0":
            return
        if choice == "1":
            selected = choose_file_from_list(files, "Salvestatud sõnumid ('sonumid/')")
            if selected is not None:
                ciphertext = read_text_file(selected)
                if ciphertext is not None:
                    print(f"Valitud fail '{selected.name}': {ciphertext}")
                    break
        elif choice == "2":
            ciphertext = input("Sisesta šifreeritud sõnum: ")
            break
        elif choice == "3":
            raw_path = input("Sisesta failitee: ").strip()
            path = Path(raw_path)
            if not path.is_file():
                print(f"Viga: faili '{path}' ei leitud.")
                continue
            ciphertext = read_text_file(path)
            if ciphertext is not None:
                break
        else:
            print("Viga: vigane valik.")

    if ciphertext is None:
        return

    shift = prompt_shift()
    plaintext = decrypt_caesar(ciphertext, shift)

    print("\n--- Tulemus ---")
    print(f"Kasutatud nihe: {shift}")
    print(f"Dešifreeritud sõnum: {plaintext}")


def workflow_brute_force() -> None:
    """2. inimene: kõikide nihkete (1..25) proovimine ja parima kandidaadi esiletõstmine."""
    print("\n=== 3) MURRA ŠIFFER LAHTI (BRUTE-FORCE) ===")
    ciphertext = input_message_or_file("šifreeritud sõnumi")
    if ciphertext is None:
        return

    candidates: list[tuple[int, str, int, int]] = []
    for shift in range(1, 26):
        decrypted = decrypt_caesar(ciphertext, shift)
        hits, total_words = score_candidate(decrypted)
        candidates.append((shift, decrypted, hits, total_words))

    best_candidate = max(
        candidates,
        key=lambda item: (item[2], item[2] / item[3] if item[3] > 0 else 0.0),
    )
    best_shift, best_text, best_hits, best_total = best_candidate

    print("\n--- Kõik 25 võimalikku nihet ---")
    for shift, decrypted, hits, total_words in candidates:
        marker = " <-- PARIM KANDIDAAT" if shift == best_shift else ""
        print(f"Nihe {shift:2d} [sõnu: {hits}/{total_words}]: {decrypted}{marker}")

    print("\n==========================================")
    print("TÕENÄOLISIM ORIGINAALSÕNUM:")
    print(f"Nihe: {best_shift}")
    print(f"Skoor (tuntud sõnu): {best_hits}/{best_total}")
    print(f"Tekst: {best_text}")
    print("==========================================")


def main() -> None:
    """Peamenüü tsükkel."""
    ensure_sonumid_dir()

    while True:
        print("\n==========================================")
        print("        CAESARI ŠIFRI CLI-PROGRAMM")
        print("==========================================")
        print("1) Šifreeri sõnum (1. inimene)")
        print("2) Dešifreeri sõnum võtmega (1. inimene)")
        print("3) Murra šiffer lahti / brute-force (2. inimene)")
        print("4) Välju")

        choice = input("Vali tegevus (1-4): ").strip()
        if choice == "1":
            workflow_encrypt()
        elif choice == "2":
            workflow_decrypt()
        elif choice == "3":
            workflow_brute_force()
        elif choice == "4":
            print("Programm lõpetab töö. Head aega!")
            break
        else:
            print("Viga: vali number vahemikus 1 kuni 4.")


if __name__ == "__main__":
    main()