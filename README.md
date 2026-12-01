# Generowanie efektów dźwiękowych

Aplikacja nakładająca na nagrania WAV efekty: opóźnienie, echo, pogłos, flanger, phaser
oraz dodatkowo tremolo, przester, chorus i bitcrusher. Algorytmy efektów są napisane
samodzielnie (NumPy, bez gotowych funkcji filtrujących).

## Uruchomienie

```
pip install -r requirements.txt
python main.py
```

## Użycie

1. Wczytaj plik WAV przyciskiem „Wczytaj plik WAV…” (przykłady są w `samples/`) albo nagraj
   dźwięk z mikrofonu: wybierz czas (3–30 s) i kliknij „Nagraj”. W trakcie nagrywania widać
   czas, poziom sygnału i przebieg na żywo. „Zatrzymaj” kończy nagranie wcześniej.
2. Zbuduj łańcuch efektów: wybierz efekt z listy i kliknij „+ Dodaj”. Kolejność zmieniasz
   strzałkami ▲ ▼ przy efekcie, a ✕ usuwa efekt. Zamiast tego możesz wybrać gotowy preset.
3. Kliknij efekt w łańcuchu, żeby ustawić jego parametry suwakami. „Domyślne” przywraca
   wartości początkowe. „Mix” to udział sygnału przetworzonego (0: oryginał, 1: tylko efekt).
4. Kliknij „Przetwórz”. Pojawią się przebiegi i spektrogramy przed i po,
   a w pasku stanu czas przetwarzania.
5. Porównaj oba nagrania przyciskami odsłuchu (na wykresach przesuwa się kursor odtwarzania)
   i zapisz wynik przyciskiem „Zapisz…”. Po zmianie parametrów przy przycisku „Przetwórz”
   pojawia się znacznik „wynik nieaktualny”.

Skróty klawiszowe (na Windowsie i Linuksie Ctrl zamiast ⌘): ⌘O wczytaj plik, ⌘↵ przetwórz,
⌘S zapisz wynik, Esc zatrzymaj odtwarzanie.

Efekty z „ogonem” (opóźnienie, echo, pogłos, chorus, flanger) wydłużają nagranie. Jeśli wynik
przekroczy zakres [−1, 1], łańcuch normalizuje go do szczytu 0,99.

## Struktura

```
audiofx/
  dsp/       wspólne bloki: bufor opóźniający, LFO, filtry grzebieniowe i all-pass, mix
  effects/   efekty (każdy to klasa z metodą process(signal))
  chain.py   łańcuch efektów
  presets.py presety
  audio/     wczytywanie/zapis WAV (SoundFile), odtwarzanie/nagrywanie (sounddevice)
  gui/       interfejs Tkinter, wykresy i spektrogramy (Matplotlib)
tests/       testy na sygnałach testowych (impuls, sinus, szum)
samples/     przykładowe nagrania wejściowe
output/      pliki wynikowe (ignorowane przez git)
```

## Testy

```
python -m pytest
```
