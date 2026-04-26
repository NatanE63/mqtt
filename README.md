# MQTT Light Switch Simulator

Symulacja komunikacji aplikacji webowej z włącznikami światła przez MQTT.

## Wymagania

- Python 3.11+
- Docker + Docker Compose

## Instalacja

```bash
pip install -r requirements.txt
```

## Uruchomienie

### 1. Broker MQTT (Mosquitto)

```bash
docker compose up -d
```

### 2. Symulator urządzenia

```bash
python -m device_simulator.simulator
```

### 3. Aplikacja webowa

```bash
uvicorn web_app.main:app --reload
```

Dokumentacja API dostępna pod: http://localhost:8000/docs

## Topiki MQTT

| Topik | Kierunek | Opis |
|---|---|---|
| `switches/register/request` | web → urządzenie | Żądanie rejestracji włącznika |
| `switches/register/ack` | urządzenie → web | Potwierdzenie rejestracji |
| `switches/{uuid}/command` | web → urządzenie | Komenda włącz/wyłącz |

## Endpointy API

| Metoda | URL | Opis |
|---|---|---|
| `POST` | `/switches` | Rejestracja nowego włącznika |
| `GET` | `/switches` | Lista wszystkich włączników |
| `POST` | `/switches/{uuid}/state` | Zmiana stanu (on/off) |
| `GET` | `/switches/{uuid}/stats` | Statystyki czasu działania |

## Przykładowe użycie

```bash
# Rejestracja włącznika (wymaga działającego symulatora)
curl -X POST http://localhost:8000/switches \
  -H "Content-Type: application/json" \
  -d '{"name": "salon"}'

# Włączenie światła
curl -X POST http://localhost:8000/switches/{uuid}/state \
  -H "Content-Type: application/json" \
  -d '{"state": "on"}'

# Wyłączenie światła
curl -X POST http://localhost:8000/switches/{uuid}/state \
  -H "Content-Type: application/json" \
  -d '{"state": "off"}'

# Statystyki
curl http://localhost:8000/switches/{uuid}/stats
```
