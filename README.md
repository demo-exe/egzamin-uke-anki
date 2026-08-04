# Egzamin UKE kat. 1 (2026) - talia Anki

Talia Anki do egzaminu w służbie radiokomunikacyjnej amatorskiej (świadectwo kategorii 1, UKE). Zbudowana z oficjalnego banku pytań UKE "Wersja 3" i zweryfikowana względem stanu prawnego z 2026 r.
Opcje (ABC) odpowiedzi pokazują się na kartach w losowej kolejności, losowanej na nowo raz dziennie.

Talia (karty, noty, weryfikacja odpowiedzi, szablon) powstała w większości przy pomocy AI (Claude), pod nadzorem człowieka.

## Zawartość

Dwie wersje do wyboru (importuj jedną):

- **`egzamin_uke_kat1_pelna.apkg`** (594 karty): komplet banku pytań + dodatki (słowniczek pojęć, alfabety literowania),
- **`egzamin_uke_kat1_egzamin.apkg`** (521 kart): wyłącznie pytania z banku UKE.

Subtalie pytań pokrywają się 1:1 z działami egzaminu, a numeracja idzie od najłatwiejszego do najtrudniejszego:

| Subtalia (wersja pełna) | Karty | Dział banku UKE |
|---|---|---|
| 1-Pojęcia i skróty | 21 | dodatek (słowniczek: w.cz., SSB, EIRP, Yagi-Uda...) |
| 2-Alfabet fonetyczny (ICAO) | 26 | dodatek (wymagany praktycznie) |
| 3-Alfabet fonetyczny (PL) | 26 | dodatek (ciekawostka) |
| 4-BHP | 40 | II |
| 5-Procedury operatorskie | 75 | III |
| 6-Przepisy | 68 | IV |
| 7-Technika | 338 | I |

W wersji "egzamin" te same cztery działy mają numery 1-4 (bez alfabetów).

## Jak działają karty

Pytania z banku UKE są kartami wielokrotnego wyboru: przód pokazuje pytanie i opcje A/B/C **w losowej kolejności**, tył podświetla poprawną opcję i dodaje krótkie wyjaśnienie (nota) oraz numer pytania w banku. Kolejność opcji losowana jest deterministycznie z treści opcji i daty: w ciągu dnia jest stała (tył zgadza się z przodem), następnego dnia jest inna. Karty literowania to zwykłe pary pytanie-odpowiedź.

Treść pytań, opcji i rysunki pochodzą słowo w słowo z aktualnego PDF UKE, łącznie z literówkami oryginału (tak będzie na egzaminie).

## Import

1. Anki: Plik -> Importuj -> wybrany plik .apkg (pełna albo egzamin, nie oba).
2. Ustaw własne limity nauki w opcjach talii (talia nie narzuca presetu).

Aktualizacja talii nowszym plikiem nadpisuje treść kart bez utraty postępu nauki (stałe GUID-y).

## Odpowiedzi i weryfikacja

UKE nie publikuje oficjalnego klucza odpowiedzi. Odpowiedzi w talii wybrano na podstawie: starej oficjalnej bazy UKE z kluczem, kluczy społecznościowych (mswietlicki, Sierra Echo) oraz własnej weryfikacji rachunkowej i prawnej. Całość sprawdzono względem:

- rozporządzenia Ministra Cyfryzacji z 19.03.2026 w sprawie pozwoleń radiowych dla służby radiokomunikacyjnej amatorskiej (Dz.U. 2026 poz. 406),
- ustawy Prawo komunikacji elektronicznej,
- banku pytań "Wersja 3" (bip.uke.gov.pl, plik `materialy_do_egzaminu_kategoria_1.pdf`).

Odpowiedzi pozostają interpretacją autorów, nie oficjalnym kluczem.

## Budowanie

`build_abc.py` buduje plik .apkg ze źródłowej talii i danych wyciągniętych z PDF UKE:

```
python3 build_abc.py full egzamin_uke_kat1_pelna.apkg     # z dodatkami
python3 build_abc.py exam egzamin_uke_kat1_egzamin.apkg   # tylko bank pytań
```

Źródłem prawdy są dwa elementy w repozytorium:

- `bank_w3.json`: pytania, opcje, indeks poprawnej odpowiedzi, nota, tagi, GUID karty i ewentualna nazwa obrazka (`img`); osobne sekcje `alfabet_icao`, `alfabet_pl` (z wariantami imion) i `pojecia` (słowniczek). Poprawka treści lub noty = edycja tego pliku.
- `media/`: obrazki do pytań, linkowane po nazwie pliku z pola `img`.

GUID-y w banku są stałe, dzięki czemu przebudowana talia importuje się jako aktualizacja istniejących kart (bez utraty postępu). Przy nowej wersji banku UKE: przeparsować nowy PDF (`pdftotext -layout` + regex na "Pytanie N/338" i opcje "A./B./C.") i zaktualizować `bank_w3.json`, zachowując GUID-y.

## Licencja

Pytania egzaminacyjne, opcje odpowiedzi i rysunki: materiał urzędowy UKE (art. 4 ustawy o prawie autorskim, nie podlega ochronie). Noty, dobór odpowiedzi, szablon kart i skrypty: CC BY-SA 4.0.

Talia nie jest oficjalnym produktem Urzędu Komunikacji Elektronicznej.
