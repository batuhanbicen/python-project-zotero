"""Crossref API'den makale bilgisi ister."""
import logging
import os
from urllib.parse import quote

import requests

from core.exceptions import APIError

logger = logging.getLogger(__name__)

API_URL = "https://api.crossref.org/works/"
TIMEOUT_SECONDS = 10


class CrossrefClient:
    def get_work(self, doi: str) -> dict:
        """DOI'yi sorgular ve gelen JSON cevabını sözlük olarak döndürür."""
        response = self._send_request(doi)
        self._check_status(response.status_code)

        try:
            return response.json()
        except ValueError as error:
            logger.error("Crossref geçersiz JSON döndürdü")
            raise APIError("Crossref'ten gelen cevap okunamadı.") from error

    def _send_request(self, doi: str) -> requests.Response:
        url = API_URL + quote(doi, safe="")
        params = {"mailto": os.environ.get("CROSSREF_MAILTO")}

        try:
            return requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
        except requests.Timeout as error:
            logger.error("Crossref zaman aşımı")
            raise APIError("Crossref zamanında cevap vermedi. Tekrar deneyin.") from error
        except requests.RequestException as error:
            logger.error("Crossref bağlantı hatası: %s", type(error).__name__)
            raise APIError("Bağlantı kurulamadı. İnternetinizi kontrol edin.") from error

    def _check_status(self, status: int) -> None:
        if status == 200:
            return

        logger.error("Crossref HTTP hatası: %s", status)
        if status == 404:
            raise APIError("Bu DOI için kaynak bulunamadı.")
        if status == 429:
            raise APIError("Çok fazla istek gönderildi. Biraz bekleyip tekrar deneyin.")
        if status >= 500:
            raise APIError("Crossref sunucusunda sorun var. Daha sonra tekrar deneyin.")
        raise APIError(f"Crossref beklenmeyen bir cevap verdi (HTTP {status}).")