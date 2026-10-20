# Plan implementacji

Każdy krok to jedna mała, sprawdzalna rzecz. Kolumna „Gotowe, gdy” mówi, po czym poznać, że krok jest skończony.

## Decyzje projektowe

Program przetwarza cały plik naraz, a pętla w Pythonie po każdej próbce jest wolna (10 s stereo to około 880 tys. iteracji na filtr). Dlatego:

- **bez sprzężenia zwrotnego** (opóźnienie, flanger, chorus): liczymy wektorowo w NumPy, przez indeksowanie tablicy przesuniętymi indeksami;
- **ze sprzężeniem o opóźnieniu D** (filtr grzebieniowy, all-pass Schroedera, echo): liczymy blokami po D próbek, bo y[n] zależy od y[n−D], więc cały blok da się policzyć jedną operacją wektorową;
- **all-pass 1. rzędu w phaserze** zależy od y[n−1], więc zostaje pętla po próbkach (przy 8 filtrach kilka sekund, akceptowalne);
- wszystkie filtry piszemy sami, bez `scipy.signal.lfilter` (pkt 2.3 konspektu);
- kod bez docstringów i komentarzy.

**Decyzja:** efekty z „ogonem” (opóźnienie, echo, pogłos) wydłużają nagranie, a nie obcinają wyniku do długości oryginału. Każdy efekt zwraca długość ogona metodą `tail()`, a `Effect.process` dopisuje tyle zer na końcu sygnału przed przetworzeniem.

**Kolejność:**

- etap 1 musi być pierwszy;
- etapy 3 i 4 zależą od etapów 1 i 2;
- etapy 5, 6 i 7 są od siebie niezależne;
- etap 8 (GUI) potrzebuje wszystkich poprzednich, ale kroki 8.1–8.4 można zacząć równolegle z etapem 3.

## Etap 0: środowisko

| # | Krok | Gotowe, gdy |
|---|---|---|
| 0.1 | Utworzyć `.venv` i zainstalować `requirements.txt` | `python -c "import numpy, soundfile, sounddevice, matplotlib"` działa |
| 0.2 | Uruchomić `python -m pytest` na pustych testach | pytest startuje bez błędów importu |
| 0.3 | Pierwszy commit szkieletu | `git log` pokazuje commit |

## Etap 1: wspólne bloki DSP (`audiofx/dsp/`)

| # | Krok | Gotowe, gdy |
|---|---|---|
| 1.1 | `delay_line.py`: opóźnienie o stałe D próbek (przesunięcie z zerami na początku) | impuls w 0 → impuls w D |
| 1.2 | `delay_line.py`: opóźnienie zmienne D(n), ułamkowe, z interpolacją liniową | D = 2,5 → impuls rozkłada się 0,5/0,5 na próbki 2 i 3 |
| 1.3 | `lfo.py`: sinusoidalne LFO w [0, 1] z parametrami częstotliwość i faza | min ≈ 0, max ≈ 1, okres = fs/f próbek |
| 1.4 | `filters.py`: `feedback_comb` liczony blokami | impuls → impulsy co D o amplitudach 1, g, g², … |
| 1.5 | `filters.py`: `schroeder_allpass` liczony blokami | energia odpowiedzi impulsowej ≈ 1 |
| 1.6 | `filters.py`: `first_order_allpass` ze współczynnikiem zmiennym w czasie (pętla) | dla stałego współczynnika \|H(f)\| ≈ 1 dla wszystkich f |
| 1.7 | Testy etapu 1 w `tests/test_dsp.py`, commit | `pytest` przechodzi |

## Etap 2: opis parametrów efektów (pod GUI)

| # | Krok | Gotowe, gdy |
|---|---|---|
| 2.1 | W `Effect` atrybut klasy `params`: lista (nazwa, etykieta, min, max, domyślna, krok); mix zawsze, 0–1 | `Effect.params` zawiera mix |
| 2.2 | Konstruktor ustawia wartości domyślne z `params`; `set_param(nazwa, wartość)` zmienia jedną | GUI może budować suwaki automatycznie |
| 2.3 | Tremolo nadpisuje `params` bez mix (konspekt go nie przewiduje) | parametry tremolo: szybkość i głębokość |

## Etap 3: efekty podstawowe (`audiofx/effects/`)

| # | Efekt | Implementacja | Gotowe, gdy |
|---|---|---|---|
| 3.1 | Opóźnienie | w = g·shift(x, D); czas 1–1000 ms, g 0–1 | impuls → g w próbce D |
| 3.2 | Echo | blokowo w = x[n−D] + g·w[n−D]; g 0–0,9 | impulsy co D, każdy g razy cichszy |
| 3.3 | Pogłos | 4 filtry grzebieniowe równolegle (29,7 / 37,1 / 41,1 / 43,7 ms), suma, potem 2 all-pass (5 i 1,7 ms, g = 0,7); wielkość pomieszczenia skaluje g filtrów grzebieniowych | ogon zanika, brak przesterowania na szumie |
| 3.4 | Flanger | D(n) = 1 ms + głębokość·9 ms·LFO(n), opóźnienie ułamkowe z kroku 1.2 | na szumie wycięcia w widmie przesuwają się w czasie |
| 3.5 | Phaser | 2–8 all-pass 1. rzędu kaskadowo, częstotliwość przesuwana LFO (200–2000 Hz); domyślny mix 0,5, bo wycięcia powstają po zsumowaniu z oryginałem | na szumie przesuwające się wycięcia |
| 3.6 | Testy w `tests/test_effects.py`, commit | | `pytest` przechodzi |

## Etap 4: efekty dodatkowe

| # | Efekt | Implementacja | Gotowe, gdy |
|---|---|---|---|
| 4.1 | Tremolo | w = x·(1 − d + d·L); LFO 1–10 Hz, d 0–1 | na sinusie obwiednia między 1−d a 1 z częstotliwością LFO |
| 4.2 | Przester | tanh(k·x)/tanh(k), k 1–50 | wyjście w [−1, 1], dla x = 1 wynik 1 |
| 4.3 | Chorus | D(n) = 20 ms + głębokość·10 ms·LFO, LFO 0,1–3 Hz | opóźnienie stale w zakresie 20–30 ms |
| 4.4 | Bitcrusher | kwantyzacja round(x·2^(b−1))/2^(b−1), potem powtórzenie co R‑tej próbki; b 1–16, R 1–50 | b = 1 → najwyżej 3 poziomy; R = 4 → stałe bloki po 4 próbki |
| 4.5 | Testy, commit | | `pytest` przechodzi |

## Etap 5: łańcuch i presety

| # | Krok | Gotowe, gdy |
|---|---|---|
| 5.1 | `EffectChain.move(i, j)` do zmiany kolejności | test kolejności |
| 5.2 | Normalizacja wyniku do szczytu 0,99, jeśli przekroczy 1 | echo z g = 0,9 nie wychodzi poza [−1, 1] |
| 5.3 | `PRESETS`: np. „Hala”, „Gitara rockowa”, „Retro konsola”, „Kosmos” | każdy preset buduje się bez błędu |
| 5.4 | `build_chain(nazwa, fs)` | preset → chain → process na szumie |
| 5.5 | Commit | |

## Etap 6: audio I/O (`audiofx/audio/`)

| # | Krok | Gotowe, gdy |
|---|---|---|
| 6.1 | `record(sekundy, fs)`: nagrywanie z mikrofonu, zwraca tablicę 1D | nagranie 3 s ma 3·fs próbek |
| 6.2 | Odtwarzanie w tle bez blokowania GUI i `stop` | `play`, a zaraz potem `stop` działa |
| 6.3 | `load_wav`: czytelny błąd dla pliku, który nie jest WAV | test z plikiem tekstowym |
| 6.4 | Commit | |

## Etap 7: wykresy (`audiofx/gui/plots.py`)

| # | Krok | Gotowe, gdy |
|---|---|---|
| 7.1 | `plot_waveform(ax, sygnał, fs, tytuł)`: oś czasu w sekundach, dla stereo kanał lewy lub średnia | rysuje się w osobnym oknie |
| 7.2 | `plot_spectrogram(ax, sygnał, fs, tytuł)`: `specgram` w skali dB | widać wycięcia flangera na szumie |
| 7.3 | Układ 2×2: przebieg i spektrogram, przed i po | jedna figura z czterema wykresami |

## Etap 8: GUI (`audiofx/gui/`)

| # | Krok | Gotowe, gdy |
|---|---|---|
| 8.1 | Szkielet okna: lewy panel sterowania, prawy panel wykresów, pasek statusu | okno się otwiera |
| 8.2 | „Wczytaj WAV”: wybór pliku, w statusie nazwa, fs, kanały, długość | wczytanie pliku z `samples/` |
| 8.3 | Lista rozwijana efektów z `ALL_EFFECTS` | widać 9 efektów |
| 8.4 | `effect_panel.py`: suwaki budowane z `params` wybranego efektu, z wartością obok | zmiana efektu przebudowuje suwaki |
| 8.5 | „Dodaj do łańcucha”, lista łańcucha, „Usuń”, „W górę”, „W dół” | łańcuch z trzech efektów |
| 8.6 | Zaznaczenie efektu na liście łańcucha ładuje jego suwaki do edycji | zmiana parametru wpływa na wynik |
| 8.7 | „Przetwórz”: `chain.process` w osobnym wątku, napis „Przetwarzanie…” | GUI nie zamarza przy pogłosie |
| 8.8 | Wykresy z etapu 7 w `FigureCanvasTkAgg`, odświeżane po przetworzeniu | wykresy przed i po |
| 8.9 | „Odtwórz oryginał”, „Odtwórz wynik”, „Stop” | odsłuch obu wersji |
| 8.10 | „Zapisz wynik” do `output/` przez okno zapisu | plik otwiera się w odtwarzaczu |
| 8.11 | „Nagraj” z czasem nagrania; nagranie staje się sygnałem wejściowym | nagranie → efekt → odsłuch |
| 8.12 | Lista presetów: wybór zastępuje łańcuch | preset ładuje się z suwakami |
| 8.13 | Błędy (brak pliku, pusty łańcuch, brak mikrofonu) → `messagebox` | żaden przypadek nie kończy się wyjątkiem w konsoli |
| 8.14 | Commit | |

## Etap 9: sprawdzenie działania (pkt 3 konspektu)

| # | Krok | Gotowe, gdy |
|---|---|---|
| 9.1 | 2–3 krótkie nagrania w `samples/` (głos, gitara lub perkusja; mono i stereo) | pliki wczytują się |
| 9.2 | Odsłuch każdego efektu i dobranie wartości domyślnych | każdy efekt brzmi zgodnie z opisem |
| 9.3 | Zrzuty spektrogramów flangera i phasera z widocznymi wycięciami | materiał do sprawozdania |
| 9.4 | Test wydajności: 30 s stereo przez każdy efekt | czasy zanotowane; phaser optymalizujemy tylko, gdy za wolny |

## Etap 10: domknięcie

| # | Krok |
|---|---|
| 10.1 | Uzupełnić `README.md` o instrukcję użycia |
| 10.2 | Przegląd kodu: brak docstringów i komentarzy, spójne nazwy |
| 10.3 | Końcowy commit i tag `v1.0` |
