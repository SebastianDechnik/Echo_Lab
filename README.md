<div align="center">

<img src="docs/logo.svg" width="96" alt="Logo Echo Lab">

# Echo Lab

**Studio efektów audio w Pythonie: nagraj lub wczytaj dźwięk, zbuduj łańcuch efektów i od razu usłysz różnicę.**

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![NumPy](https://img.shields.io/badge/DSP-NumPy-013243?logo=numpy&logoColor=white)
![Matplotlib](https://img.shields.io/badge/wykresy-Matplotlib-11557c)
![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-1f6aa5)
![Testy](https://img.shields.io/badge/testy-110%20passed-2f9e6e?logo=pytest&logoColor=white)
![Platforma](https://img.shields.io/badge/platforma-macOS%20%C2%B7%20Windows%20%C2%B7%20Linux-555555)

[Funkcje](#-funkcje) · [Efekty](#-efekty) · [Szybki start](#-szybki-start) · [Jak używać](#-jak-używać) · [Jak to działa](#-jak-to-działa) · [Testy](#-testy)

<img src="docs/screenshot.png" alt="Główne okno Echo Lab: łańcuch efektów, przebiegi i spektrogramy przed i po przetworzeniu" width="100%">

</div>

## ✨ Funkcje

- 🎛️ **9 efektów napisanych od zera.** Opóźnienie, echo, pogłos, flanger, phaser, chorus, tremolo, przester i bitcrusher. Wszystkie filtry są zaimplementowane samodzielnie w NumPy, bez `scipy.signal`.
- 🔗 **Łańcuch efektów jako tor sygnału.** Kafelki połączone liniami od wejścia do wyjścia. Kolejność zmieniasz przeciąganiem myszką, a każdy efekt możesz chwilowo pominąć bez utraty ustawień.
- ⚡ **Tryb na żywo.** Wynik przelicza się w tle chwilę po każdej zmianie suwaka. W trakcie odtwarzania nowa wersja podmienia się płynnie w tym samym miejscu nagrania.
- 🔀 **Porównanie A/B.** Jedno kliknięcie albo klawisz Tab przełącza odsłuch między oryginałem a wynikiem bez zaczynania od początku.
- 📊 **Przebiegi i spektrogramy przed i po** w logarytmicznej skali częstotliwości, z kursorem odtwarzania.
- 🎙️ **Nagrywanie z mikrofonu.** Długość 3, 5, 10 lub 30 s albo bez limitu, z miernikiem poziomu i przebiegiem rysowanym na bieżąco.
- 💾 **Formaty plików.** Wczytywanie WAV, FLAC, MP3, OGG i AIFF. Zapis wyniku jako WAV, FLAC (24 bit, bezstratnie) albo MP3.
- ⭐ **Presety.** 17 gotowych brzmień i własne presety zapisywane do pliku JSON.

<table align="center">
  <tr>
    <td align="center" width="33%"><img src="docs/chain.png" alt="Łańcuch efektów"><br><sub><b>Łańcuch efektów</b>: kafelki z podglądem parametrów</sub></td>
    <td align="center" width="33%"><img src="docs/parameters.png" alt="Parametry efektu"><br><sub><b>Parametry</b>: kliknięcie kafelka otwiera suwaki</sub></td>
  </tr>
  <tr>
    <td align="center" colspan="2"><img src="docs/recording.png" alt="Nagrywanie z mikrofonu"><br><sub><b>Nagrywanie</b>: poziom sygnału i przebieg na żywo</sub></td>
  </tr>
</table>

## 🎚️ Efekty

| Efekt | Kategoria | Parametry | Jak działa |
|---|---|---|---|
| **Opóźnienie** | Czas i przestrzeń | czas 1–1000 ms, głośność kopii, mix | Dodaje do oryginału jedną opóźnioną kopię. |
| **Echo** | Czas i przestrzeń | czas 1–1000 ms, sprzężenie 0–0,9, mix | Opóźnienie ze sprzężeniem zwrotnym: każde odbicie jest cichsze od poprzedniego. |
| **Pogłos** | Czas i przestrzeń | wielkość pomieszczenia, mix | Pogłos Schroedera: 4 równoległe filtry grzebieniowe i 2 filtry all-pass. Czas wybrzmiewania od 0,3 do 4 s. |
| **Flanger** | Modulacja | głębokość, szybkość LFO, mix | Opóźnienie 1–10 ms zmieniane przez LFO daje wędrujące wycięcia w widmie. |
| **Phaser** | Modulacja | liczba filtrów 2–8, szybkość LFO, mix | Kaskada filtrów all-pass 1. rzędu przestrajanych w zakresie 200–2000 Hz. |
| **Chorus** | Modulacja | głębokość, szybkość LFO, mix | Kopia opóźniona o 20–30 ms z pływającą wysokością brzmi jak kilka głosów naraz. |
| **Tremolo** | Modulacja | szybkość 1–10 Hz, głębokość | Okresowa zmiana głośności sterowana LFO. |
| **Przester** | Zniekształcenie | stopień 1–50, mix | Miękkie obcinanie funkcją `tanh`. |
| **Bitcrusher** | Zniekształcenie | liczba bitów 1–16, redukcja próbkowania 1–50×, mix | Kwantyzacja do mniejszej liczby bitów i powtarzanie próbek. |

**Mix** to udział sygnału przetworzonego: 0 oznacza sam oryginał, 1 sam efekt.

### Presety

17 gotowych brzmień. Każde jest dobrane pod jeden z przykładowych sampli, ale zadziała z dowolnym nagraniem.

| Preset | Łańcuch | Opis | Najlepiej z |
|---|---|---|---|
| **Nagranie w pokoju** | pogłos | Brzmi jak nagranie w zwykłym pokoju, z krótkim pogłosem | `pianino.wav` |
| **Sala koncertowa** | opóźnienie → pogłos | Duża sala z długim, ok. 4-sekundowym pogłosem | `pianino.wav` |
| **Gitara z lat 50.** | opóźnienie | Jedno szybkie odbicie, jak na płytach rock and rolla | `gitara_riff.wav` |
| **Echo w rytm muzyki** | echo → pogłos | Powtórzenia zgrane z tempem utworu 120 BPM | `syntezator.wav` |
| **Nieskończone echo** | echo | Każde uderzenie powtarza się jeszcze przez kilkanaście sekund | `perkusja.wav` |
| **Gitara elektryczna** | przester → chorus → pogłos | Klasyczne rockowe brzmienie gitary | `gitara_riff.wav` |
| **Gitara metalowa** | przester → echo → pogłos | Bardzo mocny przester z echem | `gitara_riff.wav` |
| **Falujący dźwięk** | flanger | Dźwięk powoli „przelatuje” w górę i w dół | `perkusja.wav` |
| **Gitara psychodeliczna** | phaser → pogłos | Wolno wirujące brzmienie jak w rocku lat 70. | `gitara_akordy.wav` |
| **Ściana dźwięku** | przester → chorus → echo → pogłos | Jedna gitara zamienia się w ogromny, gęsty dźwięk wybrzmiewający jeszcze 10 s | `gitara_akordy.wav` |
| **Chór** | chorus → pogłos | Jeden instrument brzmi jak kilka grających naraz | `gitara_akordy.wav` |
| **Organy** | tremolo → chorus | Pulsujące brzmienie jak z organów elektrycznych | `pianino.wav` |
| **Pulsujący syntezator** | tremolo → echo → pogłos | Dźwięk wyłącza się i włącza w rytm ósemek, jak w muzyce trance | `syntezator.wav` |
| **Muzyka z gier retro** | bitcrusher → tremolo | Brzmienie starych konsol i automatów | `syntezator.wav` |
| **Stare nagranie** | bitcrusher → tremolo → pogłos | Lekko zniszczony dźwięk z wahaniem głośności | `pianino.wav` |
| **Zepsuty głośnik** | bitcrusher → przester | Dźwięk rozpada się na trzeszczące, prostokątne fale | `pianino.wav` |
| **Echo w górach** | echo → pogłos | Długie, wyraźne odbicia i dużo przestrzeni | `syntezator.wav` |

Presety z przesterem są wyraźnie głośniejsze od oryginału, bo przester działa jak kompresor. Łańcuch wtedy normalizuje szczyt do 0,99, żeby wynik się nie przesterował cyfrowo.

> [!TIP]
> **Czy kolejność efektów ma znaczenie?** Dla opóźnienia, echa i pogłosu nie: można je dowolnie zamieniać. Dla przesteru, bitcrushera, tremolo i efektów modulacji tak: na przykład przester przed pogłosem brzmi jak gitara na scenie, a po pogłosie jak zamulony szum. Sprawdzona kolejność to zniekształcenia → modulacja → czas i przestrzeń.

## 🚀 Szybki start

**Wymagania:** Python 3.12 lub nowszy. Projekt jest rozwijany i testowany na macOS. Na Windowsie i Linuksie powinien działać bez zmian.

```bash
git clone https://github.com/SebastianDechnik/sound_effect_generator_app.git
cd sound_effect_generator_app
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Przykładowe sample

Katalog [`samples/`](samples/) zawiera nagrania do wypróbowania. Wszystkie są syntetyzowane w kodzie, więc nie mają ograniczeń licencyjnych. Skrypt `python tools/make_samples.py` generuje je od nowa w około sekundę.

| Plik | Co to jest | Jak powstał |
|---|---|---|
| `gitara_riff.wav` | Rockowy riff na akordach kwintowych, 110 BPM | Model drgającej struny Karplusa-Stronga, część dźwięków stłumiona dłonią |
| `gitara_akordy.wav` | Akordy Em, C, G, D, stereo | Ten sam model struny, struny uderzane po kolei jak przy szarpnięciu |
| `perkusja.wav` | Dwa takty perkusji, 100 BPM | Stopa z opadającą wysokością, werbel z tonu i szumu, hi-haty z przefiltrowanego szumu |
| `syntezator.wav` | Arpeggio Am, F, C, G z basem, 120 BPM | Fala piłokształtna z ciemniejącą barwą, jak przy zamykającym się filtrze |
| `pianino.wav` | Krótka melodia z akordami | Synteza addytywna z lekko nieharmonicznymi alikwotami i uderzeniem młoteczka |

> [!NOTE]
> **Linux:** Tkinter i biblioteki audio trzeba doinstalować z systemu, np. na Ubuntu: `sudo apt install python3-tk libportaudio2 libsndfile1`.

## 🕹️ Jak używać

1. **Źródło.** Kliknij „Otwórz plik” albo wybierz długość nagrania i kliknij „● Nagraj”. Opcja „∞” nagrywa, dopóki nie klikniesz „Zatrzymaj” (maksymalnie 10 minut).
2. **Łańcuch.** Wybierz preset albo dodawaj efekty przyciskiem „+ Dodaj efekt”. Kafelki przeciągasz myszką lub przesuwasz strzałkami ▲ ▼. Przełącznik na kafelku pomija efekt, a ✕ go usuwa.
3. **Parametry.** Kliknij kafelek, żeby zobaczyć suwaki efektu. „‹ Łańcuch efektów” wraca do listy.
4. **Odsłuch.** „▶ Oryginał” i „▶ Wynik” odtwarzają nagranie, a kliknięcie drugiego przycisku w trakcie odtwarzania przełącza A/B w tym samym miejscu. Z włączoną „Pętlą” możesz słuchać w kółko i jednocześnie kręcić suwakami.
5. **Zapis.** „Zapisz…” zapisuje wynik jako WAV, FLAC albo MP3. Bieżący łańcuch zachowasz jako własny preset przyciskiem „Zapisz jako…”.

Tryb **„Na żywo”** jest domyślnie włączony. Po jego wyłączeniu przetwarzasz ręcznie przyciskiem „Przetwórz”, który zmienia kolor na pomarańczowy, gdy wynik jest nieaktualny.

### Skróty klawiszowe

| Skrót | Działanie |
|---|---|
| <kbd>⌘</kbd> <kbd>O</kbd> | Otwórz plik |
| <kbd>⌘</kbd> <kbd>S</kbd> | Zapisz wynik |
| <kbd>⌘</kbd> <kbd>↵</kbd> | Przetwórz (gdy tryb na żywo jest wyłączony) |
| <kbd>Tab</kbd> | Przełącz odsłuch: oryginał ↔ wynik |
| <kbd>Esc</kbd> | Zatrzymaj odtwarzanie |

Na Windowsie i Linuksie zamiast <kbd>⌘</kbd> używasz <kbd>Ctrl</kbd>.

### Własne presety

Presety zapisane w aplikacji trafiają do pliku `user_presets.json` w katalogu projektu i są oznaczone w menu gwiazdką ★. Plik można też edytować ręcznie:

```json
{
  "Mój pogłos": [
    {"effect": "Delay", "params": {"delay_ms": 120, "gain": 0.5, "mix": 0.3}},
    {"effect": "Reverb", "params": {"room_size": 0.9, "mix": 0.5}, "enabled": false}
  ]
}
```

## 🧠 Jak to działa

```mermaid
flowchart LR
    src["🎙️ Mikrofon / 📂 Plik"] --> e1["Efekt 1"] --> e2["Efekt 2"] --> en["Efekt N"]
    en --> norm["Normalizacja<br/>(gdy szczyt > 1)"]
    norm --> play["🔊 Odsłuch"]
    norm --> save["💾 WAV · FLAC · MP3"]
    norm --> plots["📊 Przebiegi i spektrogramy"]
```

Każdy efekt dostaje sygnał z poprzedniego i oddaje przetworzony dalej. Na końcu łańcucha wynik jest normalizowany do szczytu 0,99, ale tylko gdy wychodzi poza zakres [−1, 1].

**Algorytmy.** Program przetwarza całe nagranie naraz, a pętla w Pythonie po każdej próbce byłaby wolna. Dlatego:

| Rodzaj efektu | Sposób liczenia |
|---|---|
| Bez sprzężenia zwrotnego (opóźnienie, flanger, chorus) | Wektorowo w NumPy. Opóźnienie ułamkowe zmieniane przez LFO jest liczone z interpolacją liniową. |
| Ze sprzężeniem o opóźnieniu D (echo, filtry pogłosu) | Blokami po D próbek, bo `y[n]` zależy od `y[n−D]`, więc cały blok liczy się jedną operacją wektorową. |
| Filtr all-pass 1. rzędu (phaser) | Pętla po próbkach, bo każda próbka zależy od poprzedniej. To najwolniejszy efekt. |

Efekty z ogonem (opóźnienie, echo, pogłos, chorus, flanger) wydłużają nagranie, zamiast ucinać wybrzmienie.

**Tryb na żywo.** Zmiana suwaka uruchamia przeliczenie po 60 ms, w osobnym wątku, na kopii łańcucha, więc interfejs nie zamarza. Jeśli w międzyczasie zmienisz coś jeszcze, nieaktualny wynik jest odrzucany i liczony od nowa. Odtwarzacz trzyma jeden otwarty strumień audio i podmienia w nim bufor z 10-milisekundowym przenikaniem, dlatego zmiana brzmienia w trakcie słuchania nie trzeszczy. Kursor odtwarzania rysuje się techniką blittingu, a pełne przerysowanie wykresów następuje dopiero ok. 0,45 s po ostatniej zmianie.

```mermaid
flowchart TB
    gui["audiofx/gui<br/>okno, łańcuch, wykresy"] --> chain["audiofx/chain.py<br/>łańcuch efektów"]
    gui --> audio["audiofx/audio<br/>pliki, odtwarzanie, nagrywanie"]
    gui --> presets["audiofx/presets.py<br/>presety"]
    chain --> effects["audiofx/effects<br/>9 efektów"]
    presets --> effects
    effects --> dsp["audiofx/dsp<br/>linia opóźniająca, LFO, filtry, mix"]
```

## 🗂️ Struktura projektu

```
sound_effect_generator_app/
├── main.py                 punkt startowy aplikacji
├── audiofx/
│   ├── dsp/                bloki DSP: linia opóźniająca, LFO, filtry grzebieniowe i all-pass, mix
│   ├── effects/            efekty, każdy to klasa z metodą process(signal)
│   ├── chain.py            łańcuch efektów z obejściem i normalizacją
│   ├── presets.py          presety wbudowane i własne (JSON)
│   ├── audio/              wczytywanie i zapis plików, odtwarzanie i nagrywanie
│   └── gui/                interfejs: okno, kafelki łańcucha, panel nagrywania, wykresy
├── tests/                  testy na sygnałach testowych (impuls, sinus, szum)
├── tools/make_samples.py   generator przykładowych nagrań
├── samples/                przykładowe nagrania wejściowe
├── output/                 miejsce na wyniki (ignorowane przez git)
└── docs/                   logo i zrzuty ekranu do README
```

## 🧪 Testy

```bash
python -m pytest
```

110 testów sprawdza:
- bloki DSP, np. czy impuls przesuwa się o zadane opóźnienie, a filtr all-pass zachowuje energię;
- każdy efekt na sygnałach testowych;
- łańcuch i presety;
- zapis i odczyt plików WAV, FLAC i MP3;
- odtwarzacz i rejestrator, na atrapach strumieni audio, więc testy nie potrzebują głośników ani mikrofonu.

## 👤 Autor

[@SebastianDechnik](https://github.com/SebastianDechnik)
