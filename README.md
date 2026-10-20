# Generowanie efektów dźwiękowych

Aplikacja nakładająca na nagrania WAV efekty: opóźnienie, echo, pogłos, flanger, phaser
oraz dodatkowo tremolo, przester, chorus i bitcrusher. Algorytmy efektów są napisane
samodzielnie (NumPy, bez gotowych funkcji filtrujących).

## Uruchomienie

```
pip install -r requirements.txt
python main.py
```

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
