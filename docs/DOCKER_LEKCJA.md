# Docker na przykładzie Chart Forge

Czytaj tę lekcję obok Dockerfile. Polecenia wykonuj dopiero na komputerze z działającym Dockerem. Podczas przygotowania repo nie budowano obrazu. Pierwszą rzeczywistą weryfikację zapewni zadanie `docker` w GitHub Actions po publikacji.

## Obraz, kontener i wynik

**Obraz** zawiera Pythona, zależności i aplikację. **Kontener** to uruchomiony egzemplarz obrazu, z własnym widokiem systemu plików. **Dockerfile** opisuje budowę obrazu, nie jest wykonywany od początku przy każdym renderowaniu.

Chart Forge jest programem CLI. Tworzy wykres i kończy pracę. Nie otwiera portu. Wynik zapisujemy w katalogu hosta, bo sam kontener może zostać usunięty.

## Dockerfile, linia po linii

Numery dotyczą pierwszej wersji wzorca. Po zmianach kieruj się treścią instrukcji. Puste wiersze i zwykłe komentarze porządkują plik, nie wykonują poleceń.

| Linia | Fragment | Dlaczego jest potrzebny |
|---|---|---|
| 1 | `# syntax=docker/dockerfile:1` | Wybiera frontend BuildKit, obsługujący montowania podczas budowy. Builder może go pobrać. |
| 3 | Komentarz o wheels | Zapowiada rozdzielenie budowania paczek od uruchamiania. |
| 4 | `FROM python:3.12-slim AS builder` | Rozpoczyna etap budowy na oficjalnym Pythonie 3.12 w małym obrazie linuksowym. `builder` to nazwa etapu. |
| 5 | `WORKDIR /build` | Ustawia katalog roboczy kolejnych poleceń wewnątrz etapu. |
| 6 | `COPY pyproject.toml README.md LICENSE ./` | Dostarcza metadane wymagane do spakowania projektu. Źródła COPY są względne wobec kontekstu budowy. |
| 7 | `COPY src/ ./src/` | Kopiuje kod pakietu, zamiast całego katalogu autora. |
| 8 | `pip wheel ... .` | Buduje wheel aplikacji i zbiera wheels zależności w `/wheels`. Kropka oznacza lokalny projekt. Ten etap może pobierać zależności. |
| 10 | Komentarz o świeżej bazie | Drugi etap nie będzie dziedziczył całego `/build`. |
| 11 | `FROM python:3.12-slim AS runtime` | Zaczyna końcowy obraz od czystej bazy. To multi-stage: wynik pierwszego etapu przekazujemy selektywnie. |
| 12 | `LABEL ...source=...` | Zapisuje adres repo w metadanych OCI obrazu. Niczego tam nie wysyła. |
| 13 | `...licenses="MIT"` | Opisuje licencję projektu. Biblioteki zachowują własne licencje. |
| 14 | `...title="Chart Forge"` | Dodaje nazwę obrazu. Ukośnik odwrotny przedłuża instrukcję na kolejny wiersz. |
| 16 | Komentarz o cache | Wyjaśnia wybór zapisywalnego katalogu tymczasowego. |
| 17 | `PYTHONDONTWRITEBYTECODE=1` | Python nie dopisuje `.pyc` obok kodu. |
| 18 | `PYTHONUNBUFFERED=1` | Komunikaty trafiają na wyjście bez zbędnego buforowania. |
| 19 | `PIP_NO_CACHE_DIR=1` | Pip nie zachowuje dodatkowego cache pobranych paczek. |
| 20 | `MPLBACKEND=Agg` | Matplotlib renderuje bez okna i serwera graficznego. |
| 21 | `MPLCONFIGDIR=/tmp/matplotlib` | Matplotlib ma miejsce na konfigurację i cache fontów. |
| 22 | `XDG_CACHE_HOME=/tmp/cache` | Ustala lokalizację innych standardowych cache. |
| 23 | `HOME=/tmp` | Pozwala działać także z numerem użytkownika hosta, nieobecnym w `/etc/passwd` obrazu. |
| 25 | Komentarz o wheels | Pliki instalacyjne będą widoczne tylko w jednym kroku. |
| 26 | `RUN --network=none --mount=...from=builder...` | Chwilowo udostępnia wheels z pierwszego etapu, domyślnie tylko do odczytu. Ten krok ma wyłączoną sieć. |
| 27 | `pip install --no-cache-dir --no-index --find-links=/wheels chartforge` | Instaluje wyłącznie lokalne wheels. Brak zależności kończy krok błędem zamiast pobierania jej z internetu. |
| 28 | `pip check` | Sprawdza zgodność zależności, ale nie zastępuje testu renderowania. |
| 29 | `groupadd --gid 10001 app` | Tworzy grupę procesu aplikacji. |
| 30 | `useradd --uid 10001 ...` | Tworzy użytkownika bez powłoki logowania i osobnego katalogu domowego. |
| 31 | `mkdir -p /app /out` | Tworzy katalog adaptera i katalog wyników. |
| 32 | `chown app:app /out` | Pozwala zapisywać do `/out` obrazu, dopóki montowanie hosta nie zasłoni tego katalogu. |
| 33 | `WORKDIR /app` | Ustala katalog roboczy programu. |
| 34 | `COPY docker/entrypoint.py ...` | Dodaje mały adapter kontenera. Właściwy pakiet jest już zainstalowany z wheel. |
| 36 | Komentarz o uprawnieniach | Renderowanie pliku nie wymaga roota. |
| 37 | `USER 10001:10001` | Ustawia nieuprzywilejowanego użytkownika i grupę. |
| 38 | `ENTRYPOINT ["python", ...]` | Wskazuje program. Forma JSON zachowuje argumenty jako osobne elementy, bez dodatkowej powłoki. |
| 39 | `CMD ["--help"]` | Domyślne argumenty. Argumenty po nazwie obrazu w `docker run` je zastępują. |

Adapter jest potrzebny, bo obecny CLI ma osobne komendy `demo` i `render`. Dla `render --demo` tworzy tymczasowy CSV przez oryginalną komendę, przekazuje go do oryginalnego renderera i usuwa plik. Kod `src/chartforge` nie został zmieniony.

## Kontekst, warstwy i cache

W `docker build -t chart-forge .` ostatnia kropka to **kontekst budowy**. `.dockerignore` wyklucza z niego `.git`, środowiska wirtualne, cache, sekrety i `out`. To osobny plik od `.gitignore`. Mała galeria zostaje w kontekście, ale nie trafia do obrazu: COPY wybiera konkretne pliki.

COPY i RUN mogą tworzyć warstwy zmian plików. Zmiana źródeł unieważnia cache późniejszych kroków. ENV, USER i ENTRYPOINT opisują też konfigurację, nie każda linia oznacza duży nowy zestaw plików. Podejrzyj warstwy: `docker history chart-forge`.

Usunięcie pliku w późniejszej warstwie nie usuwa jego bajtów ze starszej warstwy. Dlatego nie kopiujemy wheels do końcowego obrazu, aby potem je kasować. Montowanie BuildKit udostępnia je chwilowo. Pozostaje zainstalowany pakiet z zależnościami oraz Python.

Tag `python:3.12-slim` i zakresy wersji w `pyproject.toml` mogą z czasem wskazywać nowsze wydania. Wzorzec nie gwarantuje identycznego bajtowo obrazu po roku. Do ścisłej odtwarzalności potrzebne byłyby świadomie utrzymywane digesty i blokada wersji zależności.

## Pięć komend na start

### 1. Build: utwórz obraz

```bash
docker build -t chart-forge .
```

Pierwsze wykonanie potrzebuje dostępu do obrazów i pakietów. Nie publikuje obrazu.

### 2. Run: uruchom program

```bash
mkdir -p out
docker run --name chartforge-demo --network none --user "$(id -u):$(id -g)" \
  -v "$PWD/out:/out" chart-forge render --demo --tf 4h --out /out/chart.png
```

Wykonuj z konta użytkownika, nie roota. `-v` montuje katalog hosta w kontenerze. Po lewej jest Twój `out`, po prawej `/out` widziane przez program. Dopasowanie UID/GID rozwiązuje problem praw zapisu na Linuksie. `chown` w Dockerfile nie zmienia właściciela katalogu hosta zasłaniającego `/out`.

Nie dodajemy `--rm`, aby zachować kontener do ćwiczenia logów. Przed kolejnym użyciem tej samej nazwy usuń zakończony kontener przez `docker rm chartforge-demo` albo wybierz nową nazwę. PNG w katalogu hosta zostaje.

### 3. Logs: przeczytaj wynik

```bash
docker logs chartforge-demo
```

Stan „Exited (0)” jest sukcesem tego CLI, nie awarią serwera. Kontenera uruchomionego z `--rm` nie będzie już po zakończeniu.

### 4. Exec: obejrzyj działający kontener

`exec` nie działa na zakończonym rendererze. Utwórz osobny kontener diagnostyczny, obejrzyj użytkownika i usuń go:

```bash
docker run -d --name chartforge-debug --network none --entrypoint sleep chart-forge 600
docker exec chartforge-debug id
docker rm -f chartforge-debug
```

Oczekiwany UID/GID to 10001. Ostatnie polecenie usuwa tylko nazwany kontener diagnostyczny. Zmiany przez `exec` nie poprawiają Dockerfile i znikną z usuniętym kontenerem.

### 5. Prune: posprzątaj świadomie

```bash
docker image prune
```

Przeczytaj pytanie Dockera przed potwierdzeniem. Polecenie usuwa nieużywane obrazy bez tagu w całym lokalnym Dockerze, nie tylko tego projektu. Nie dopisuj bez zrozumienia `-a`, `--volumes` ani `-f`. Usunięcie cache może wydłużyć kolejną budowę.

## Typowe błędy

- **Brak obrazu lub paczek offline:** offline działa renderowanie już zbudowanego obrazu, nie pierwsza budowa.
- **Permission denied przy `/out`:** utwórz katalog hosta i dopasuj UID/GID. Nie rozwiązuj tego rootem ani `chmod 777`.
- **CSV jest katalogiem:** krótki zapis `-v` może utworzyć brakującą ścieżkę jako katalog. Sprawdź istnienie pliku; wejście montuj tylko do odczytu.
- **Zły katalog w terminalu:** kropka w `build` i `$PWD` odnoszą się do miejsca wykonania polecenia.
- **Spacje rozbijają ścieżkę:** zachowaj cudzysłowy wokół argumentów ze ścieżkami.
- **`render --demo` nie działa poza kontenerem:** to ułatwienie entrypointa, nie nowa flaga aplikacji instalowanej przez pip.
- **„Testy zielone, więc obraz działa”:** lokalny pytest sprawdza kod i adapter. Dopiero CI buduje obraz, uruchamia entrypoint bez sieci i sprawdza PNG 1600 × 960 oraz użytkownika non-root.

Po lekcji powinieneś umieć wskazać: co zostaje w obrazie, co istnieje tylko podczas budowy, gdzie zapisuje się wynik i dlaczego ten CLI nie potrzebuje mapowania portów.
