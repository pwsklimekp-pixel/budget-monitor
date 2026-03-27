# Budget Monitor – miesięczny monitoring budżetu sprzedaży i produkcji

Aplikacja webowa w **Streamlit** do monitorowania:
- budżetu miesięcznego,
- planu sprzedaży,
- wykonania sprzedaży,
- wykonania produkcji,
- odchyleń kwotowych i procentowych,
- realizacji handlu przez produkcję.

## Funkcje
- formularz dodawania rekordów,
- zapis do **SQLite**,
- eksport danych i raportu do **Excel**,
- dashboard z wykresami,
- filtrowanie po miesiącu i kategorii,
- edycja i usuwanie rekordów,
- podsumowania KPI.

## Uruchomienie

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Struktura
```txt
budget_monitor/
├── app.py
├── requirements.txt
├── README.md
├── budget_monitor.db      # tworzy się automatycznie
└── utils/
    ├── calculations.py
    ├── charts.py
    ├── db.py
    └── storage.py
```
