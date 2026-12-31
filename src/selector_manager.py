import json
import logging
import os
import sys
import requests

from settings import REMOTE_SELECTORS_URL, SELECTORS_TIMEOUT

# Arquivo local bundled junto ao projeto (fallback principal)
BASE_DIR = getattr(
    sys, '_MEIPASS',
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
)
BUNDLED_SELECTORS_PATH = os.path.join(BASE_DIR, 'selectors.json')

# Arquivo de cache salvo na pasta do usuário (garante escrita mesmo no .exe)
CACHE_SELECTORS_PATH = os.path.join(
    os.path.expanduser('~'),
    '.zapline',
    'selectors.json',
)


def _read_json_file(path):
    """Lê um arquivo JSON e retorna um dicionário, ou None se falhar."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
        logging.warning(f'[SELECTORS] Conteúdo inválido em {path}: esperado um objeto JSON.')
    except Exception as exc:
        logging.warning(f'[SELECTORS] Falha ao ler {path}: {exc}')
    return None


def _save_cache(data):
    """Salva os seletores baixados localmente para uso offline futuro."""
    try:
        os.makedirs(os.path.dirname(CACHE_SELECTORS_PATH), exist_ok=True)
        with open(CACHE_SELECTORS_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as exc:
        logging.warning(f'[SELECTORS] Não foi possível salvar o cache local em {CACHE_SELECTORS_PATH}: {exc}')


def load_selectors():
    """
    Carrega os seletores CSS na seguinte ordem de prioridade:
    1. URL remota (REMOTE_SELECTORS_URL) com timeout rápido, salvando cache local.
    2. Cache local em ~/.zapline/selectors.json (para execuções offline).
    3. Arquivo selectors.json bundled no projeto.

    As chaves remotas/cache são mescladas sobre o arquivo bundled para evitar
    KeyError caso alguma chave nova não exista no JSON antigo.
    """
    base_selectors = _read_json_file(BUNDLED_SELECTORS_PATH) or {}

    if REMOTE_SELECTORS_URL:
        try:
            response = requests.get(REMOTE_SELECTORS_URL, timeout=SELECTORS_TIMEOUT)
            response.raise_for_status()
            remote_data = response.json()

            if isinstance(remote_data, dict):
                merged = {**base_selectors, **remote_data}
                _save_cache(merged)
                logging.info('[SELECTORS] Seletores atualizados a partir da URL remota.')
                return merged
            else:
                logging.warning('[SELECTORS] JSON remoto inválido (esperado dicionário). Usando fallback local.')
        except Exception as exc:
            logging.warning(f'[SELECTORS] Falha ao baixar seletores remotos ({exc}). Usando fallback local.')

    cached_selectors = _read_json_file(CACHE_SELECTORS_PATH)
    if cached_selectors:
        logging.info(f'[SELECTORS] Usando seletores em cache local ({CACHE_SELECTORS_PATH}).')
        return {**base_selectors, **cached_selectors}

    logging.info(f'[SELECTORS] Usando seletores locais padrão ({BUNDLED_SELECTORS_PATH}).')
    return base_selectors
