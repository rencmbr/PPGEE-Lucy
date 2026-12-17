"""Return jcr for papers from the collected JCR CSVs in ./jcr_qualis/jcr_2025."""

_CACHE_MAPA_JCR = None


def _get_mapa_jcr(jcr_dir='./jcr_qualis/jcr_2025'):
    global _CACHE_MAPA_JCR
    if _CACHE_MAPA_JCR is None:
        from ppgee_resources.credenciamentoppgee import carrega_tabela_jcr

        _CACHE_MAPA_JCR = carrega_tabela_jcr(jcr_dir)
    return _CACHE_MAPA_JCR


def paperjcr(ls_per_issn, jcr_dir='./jcr_qualis/jcr_2025'):
    """Return jcr for papers using only the collected JCR files in jcr_dir."""
    from ppgee_resources.credenciamentoppgee import normaliza_issn

    mapa_jcr = _get_mapa_jcr(jcr_dir)
    ls_jcr = []
    for issn in ls_per_issn:
        issn_norm = normaliza_issn(issn)
        jcr = mapa_jcr.get(issn_norm, -99.0)
        ls_jcr.append(-99 if jcr == -99.0 else jcr)
    return ls_jcr
