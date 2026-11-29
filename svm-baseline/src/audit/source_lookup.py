import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from audit_common import AUDIT, read_json, write_json

CACHE_DIR = AUDIT / "labels" / "cache"
USER_AGENT = "MarineSee-Version2-audit/1.0"
BATCH_SIZE = 100


def cache_path(observation_id):
    return CACHE_DIR / f"{observation_id}.json"


def api_url(observation_id):
    return "https://api.inaturalist.org/v1/observations/" + urllib.parse.quote(str(observation_id))


def batch_url(observation_ids):
    query = urllib.parse.urlencode({
        "id": ",".join(str(value) for value in observation_ids),
        "per_page": len(observation_ids) + 5,
        "order": "asc",
        "order_by": "id",
    })
    return "https://api.inaturalist.org/v1/observations?" + query


def compact_taxon(taxon):
    if not taxon:
        return None
    return {
        "id": taxon.get("id"),
        "name": taxon.get("name"),
        "rank": taxon.get("rank"),
        "rank_level": taxon.get("rank_level"),
        "parent_id": taxon.get("parent_id"),
        "is_active": taxon.get("is_active"),
    }


def compact_observation(observation):
    return {
        "observation_id": str(observation["id"]),
        "quality_grade": observation.get("quality_grade"),
        "created_at": observation.get("created_at"),
        "updated_at": observation.get("updated_at"),
        "uri": observation.get("uri"),
        "taxon": compact_taxon(observation.get("taxon")),
        "photos": [
            {
                "id": str(photo.get("id")),
                "license_code": photo.get("license_code"),
                "attribution": photo.get("attribution"),
                "url": photo.get("url"),
            }
            for photo in observation.get("photos", [])
        ],
        "identifications": [
            {
                "id": identification.get("id"),
                "taxon": compact_taxon(identification.get("taxon")),
                "current": identification.get("current"),
                "category": identification.get("category"),
                "disagreement": identification.get("disagreement"),
                "created_at": identification.get("created_at"),
                "user": (identification.get("user") or {}).get("login"),
            }
            for identification in observation.get("identifications", [])
        ],
    }


def empty_payload(observation_id, status, error=""):
    return {
        "observation_id": str(observation_id),
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_url": api_url(observation_id),
        "status": status,
        "error": error,
    }


def fetch_batch(observation_ids):
    url = batch_url(observation_ids)
    last_error = "unknown error"
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=45) as response:
                document = json.loads(response.read().decode("utf-8"))
            return {str(item["id"]): item for item in document.get("results", [])}, None
        except urllib.error.HTTPError as error:
            last_error = f"HTTP {error.code}"
            if error.code in (400, 404):
                break
            time.sleep(2 * (attempt + 1))
        except Exception as error:
            last_error = f"{type(error).__name__}: {error}"
            time.sleep(2 * (attempt + 1))
    return {}, last_error


def fetch_one(observation_id):
    url = api_url(observation_id)
    error = "unknown error"
    for attempt in range(5):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                document = json.loads(response.read().decode("utf-8"))
            if document.get("total_results") == 1 and document.get("results"):
                return write_payload(observation_id, document["results"][0])
            return write_payload(observation_id, None)
        except urllib.error.HTTPError as http_error:
            error = f"HTTP {http_error.code}"
            if http_error.code == 404:
                return write_payload(observation_id, None)
            time.sleep(2 * (attempt + 1))
        except Exception as caught:
            error = f"{type(caught).__name__}: {caught}"
            time.sleep(2 * (attempt + 1))
    return write_payload(observation_id, None, error)


def retry_errors():
    identifiers = sorted(path.stem for path in CACHE_DIR.glob("*.json")
                         if read_json(path).get("status") == "error")
    for number, observation_id in enumerate(identifiers, 1):
        fetch_one(observation_id)
        if number % 20 == 0:
            print(f"retried {number}/{len(identifiers)}", flush=True)
    return len(identifiers)


def write_payload(observation_id, observation, error=None):
    if observation is not None:
        payload = empty_payload(observation_id, "ok")
        payload["observation"] = compact_observation(observation)
    elif error:
        payload = empty_payload(observation_id, "error", error)
    else:
        payload = empty_payload(observation_id, "missing", "observation not returned by iNaturalist")
    write_json(cache_path(observation_id), payload)
    return payload


def lookup_all(observation_ids, refresh=False, workers=6):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    identifiers = [str(value) for value in observation_ids]
    cached = {}
    if not refresh:
        for observation_id in identifiers:
            path = cache_path(observation_id)
            if path.exists():
                cached[observation_id] = read_json(path)
    pending = [value for value in identifiers if value not in cached]
    cached_before = len(cached)
    for start in range(0, len(pending), BATCH_SIZE):
        batch = pending[start:start + BATCH_SIZE]
        observations, error = fetch_batch(batch)
        for observation_id in batch:
            cached[observation_id] = write_payload(
                observation_id, observations.get(observation_id), error)
        print(f"looked up {start + len(batch)}/{len(pending)}", flush=True)
    return cached, {
        "unique_observations": len(identifiers),
        "cached_before": cached_before,
        "lookup_sources": {"network": len(pending), "cache": cached_before},
    }
