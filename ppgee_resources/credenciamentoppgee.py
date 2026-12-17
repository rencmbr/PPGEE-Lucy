# CALCULA OS INDICADORES USADOS NO PPGEE COM A FINALIDADE DE CREDENCIAMENTO
# CONFORME A RESOLUÇÃO 01/2026 (DE 16 DE NOVEMBRO DE 2026)
#
# Critérios principais (Resolução 01/2026):
# - Art. 2°, item 1: artigos em periódicos científicos nos últimos 4 anos
#   calendário com fator de impacto JCR >= 1.5 (sem uso de Qualis).
# - Art. 2°, item 2: patentes concedidas nos últimos 4 anos calendário.
# - Art. 2°, item 3: nd_i = número de docentes candidatos autores da produção.
# - Art. 3°: índice pd = soma_{i=1..n} (1 / nd_i).
# - Art. 4° e Art. 5°: limiar de credenciamento pd >= 2, com remoção iterativa
#   dos docentes de menor índice pd enquanto o menor pd < 2.
#
# A versão anterior (Resolução 04/2024, baseada em Qualis + JCR) foi mantida
# em ppgee_resources/credenciamentoppgee_old.py para compatibilidade.

import glob
import json
import os
import re
import unicodedata
import urllib.error
import urllib.request
from collections import OrderedDict
from datetime import datetime
from fractions import Fraction

import pandas as pd

import ppgee_resources.authorsclassification as ac
from ppgee_resources.lista_categorias_jcr import gera_planilha_categorias_jcr
from resources.support_functions import yearlimit_forfilter


def extrai_ano_data_string_sem_barras(data_str):
    if data_str != '':
        return datetime.strptime(data_str, '%d%m%Y').year
    else:
        return 0


def normaliza_issn(issn):
    """Normaliza um ISSN removendo hifens/espaços e preenchendo com zeros à esquerda (8 dígitos)."""
    if pd.isna(issn):
        return ''
    s = re.sub(r'[^0-9Xx]', '', str(issn).strip()).upper()
    if not s:
        return ''
    return s.zfill(8)


def normaliza_jcr(valor):
    """Converte um valor textual de JCR em float."""
    if pd.isna(valor):
        return -99.0
    s = str(valor).strip()
    if s == '' or s == '-99' or s.upper() in ('N/A', 'NA', 'NAN', 'NONE'):
        return -99.0
    if s.startswith('<'):
        try:
            return float(s[1:].replace(',', '.')) / 2.0
        except ValueError:
            return -99.0
    s = s.replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return -99.0


def _localiza_cabecalho_e_separador_csv(filepath, max_lines=20):
    """Localiza a linha de cabeçalho (pulando metadados da Clarivate) e detecta o separador."""
    with open(filepath, 'r', encoding='utf-8-sig', errors='replace') as f:
        lines = [f.readline() for _ in range(max_lines)]

    for idx, line in enumerate(lines):
        upper = line.upper()
        if 'ISSN' in upper and ('JIF' in upper or 'JCR' in upper or 'IMPACT FACTOR' in upper):
            counts = {sep: line.count(sep) for sep in (',', ';', '\t')}
            return idx, max(counts, key=counts.get)

    # Fallback: primeira linha não vazia
    for idx, line in enumerate(lines):
        if line.strip():
            counts = {sep: line.count(sep) for sep in (',', ';', '\t')}
            return idx, max(counts, key=counts.get)
    return 0, ','


def _carrega_arquivo_jcr(filepath, mapa_jcr, mapa_jcr_meta=None):
    """Lê um único arquivo CSV ou XLSX de JCR e consolida em mapa_jcr (e opcionalmente mapa_jcr_meta)."""
    if filepath.lower().endswith(('.xlsx', '.xls')):
        df_jcr = pd.read_excel(filepath, dtype=str)
    else:
        header_idx, sep = _localiza_cabecalho_e_separador_csv(filepath)
        df_jcr = pd.read_csv(
            filepath,
            sep=sep,
            skiprows=header_idx,
            header=0,
            index_col=False,
            dtype=str,
            encoding='utf-8-sig',
            encoding_errors='replace',
            low_memory=False,
        )

    # Identifica a coluna de JCR/JIF
    col_map = {str(c).strip().upper(): c for c in df_jcr.columns}
    jcr_col = None
    for candidate in ('JCR', 'JIF', 'JOURNAL IMPACT FACTOR', 'IMPACT FACTOR'):
        if candidate in col_map:
            jcr_col = col_map[candidate]
            break
    if jcr_col is None:
        for upper_name, orig_name in col_map.items():
            if upper_name.endswith(' JIF') or 'IMPACT FACTOR' in upper_name:
                jcr_col = orig_name
                break
    if jcr_col is None:
        raise ValueError(
            f"Não foi possível identificar a coluna de JCR/JIF no arquivo '{filepath}'."
        )

    # Identifica as colunas de ISSN disponíveis
    issn_cols = []
    for candidate in ('ISSN_A', 'ISSN_B', 'ISSN', 'EISSN', 'PRINT ISSN', 'ELECTRONIC ISSN'):
        if candidate in col_map:
            issn_cols.append(col_map[candidate])
    if not issn_cols:
        raise ValueError(
            f"Não foi possível identificar colunas de ISSN no arquivo '{filepath}'."
        )

    # Identifica a coluna opcional de nome do periódico
    journal_col = None
    for candidate in ('JOURNAL NAME', 'FULL JOURNAL TITLE', 'JOURNAL', 'TITLE'):
        if candidate in col_map:
            journal_col = col_map[candidate]
            break

    cols_to_read = issn_cols + [jcr_col] + ([journal_col] if journal_col else [])
    for _, row in df_jcr[cols_to_read].iterrows():
        jcr_val = normaliza_jcr(row[jcr_col])
        issns_linha = []
        for col in issn_cols:
            cell = row[col]
            if pd.isna(cell):
                continue
            for token in re.split(r'[,;\s]+', str(cell)):
                issn_norm = normaliza_issn(token)
                if len(issn_norm) == 8 and issn_norm not in issns_linha:
                    issns_linha.append(issn_norm)

        if not issns_linha:
            continue

        nome_jcr = ''
        if journal_col and pd.notna(row[journal_col]):
            nome_jcr = str(row[journal_col]).strip()

        chave = '|'.join(sorted(issns_linha))
        for issn_norm in issns_linha:
            if issn_norm not in mapa_jcr or (mapa_jcr[issn_norm] == -99.0 and jcr_val != -99.0):
                mapa_jcr[issn_norm] = jcr_val
            if mapa_jcr_meta is not None:
                prev = mapa_jcr_meta.get(issn_norm)
                if prev is None or (len(issns_linha) > len(prev['CHAVE'].split('|'))):
                    mapa_jcr_meta[issn_norm] = {
                        'CHAVE': chave,
                        'JOURNAL': nome_jcr or (prev['JOURNAL'] if prev else ''),
                    }
                elif not prev['JOURNAL'] and nome_jcr:
                    prev['JOURNAL'] = nome_jcr


def carrega_tabela_jcr_com_metadados(jcr_file='./jcr_qualis/jcr_2025'):
    """Carrega JCR e metadados canônicos de periódicos (para unificar ISSN/eISSN)."""
    mapa_jcr = {}
    mapa_jcr_meta = {}
    if os.path.isdir(jcr_file):
        arquivos = sorted(
            f
            for f in glob.glob(os.path.join(jcr_file, '*'))
            if os.path.isfile(f) and f.lower().endswith(('.csv', '.xlsx', '.xls'))
        )
        if not arquivos:
            raise FileNotFoundError(
                f"Nenhum arquivo CSV/XLSX de JCR encontrado na pasta '{jcr_file}'."
            )
        for arq in arquivos:
            _carrega_arquivo_jcr(arq, mapa_jcr, mapa_jcr_meta)
        print(f"Carregados {len(arquivos)} arquivo(s) de JCR da pasta '{jcr_file}' ({len(mapa_jcr)} ISSNs indexados).")
    else:
        _carrega_arquivo_jcr(jcr_file, mapa_jcr, mapa_jcr_meta)
    return mapa_jcr, mapa_jcr_meta


def carrega_tabela_jcr(jcr_file='./jcr_qualis/jcr_2025'):
    """Carrega um arquivo (CSV/XLSX) ou todos os CSVs/XLSXs de uma pasta e retorna {ISSN_8DIG: float_jcr}."""
    mapa_jcr, _ = carrega_tabela_jcr_com_metadados(jcr_file)
    return mapa_jcr


def _normaliza_doi(doi):
    """Normaliza DOI para comparação (minúsculas, sem prefixo URL)."""
    if pd.isna(doi):
        return ''
    s = str(doi).strip().lower()
    s = re.sub(r'^https?://(dx\.)?doi\.org/', '', s)
    if s in ('', 'vazio', 'nan', 'none'):
        return ''
    return s


def _chave_artigo(doi, title):
    """Retorna chave única do artigo (preferencialmente DOI normalizado; fallback: título normalizado)."""
    d = _normaliza_doi(doi)
    if d:
        return 'DOI::' + d
    return 'TITLE::' + _normaliza_texto_chave(title)


def _deduplica_artigos_intra_docente(df):
    """Remove artigos duplicados no Lattes de um mesmo docente (mesmo DOI ou título normalizado)."""
    if df.empty:
        return df
    df = df.copy()
    df['_DOI_NORM'] = df['DOI'].apply(_normaliza_doi) if 'DOI' in df.columns else ''
    df['_TITLE_NORM'] = df['TITLE'].apply(_normaliza_texto_chave)
    df['_HAS_DOI'] = (df['_DOI_NORM'] != '').astype(int)
    df = df.sort_values(by=['ID', '_HAS_DOI', 'YEAR'], ascending=[True, False, False])

    keep_indices = []
    seen_doi = set()
    seen_title = set()
    for idx, row in df.iterrows():
        doc_id = row['ID']
        d = row['_DOI_NORM']
        t = row['_TITLE_NORM']
        if d and (doc_id, d) in seen_doi:
            continue
        if t and (doc_id, t) in seen_title:
            continue
        keep_indices.append(idx)
        if d:
            seen_doi.add((doc_id, d))
        if t:
            seen_title.add((doc_id, t))

    removidos = len(df) - len(keep_indices)
    if removidos > 0:
        print(f"Removido(s) {removidos} artigo(s) duplicado(s) intra-docente na faixa de anos.")
    return (
        df.loc[keep_indices]
        .drop(columns=['_DOI_NORM', '_TITLE_NORM', '_HAS_DOI'])
        .reset_index(drop=True)
    )


def reconcilia_num_docentes_artigos(artigos_na_faixa_de_anos):
    """Garante nd_i consistente entre coautores candidatos do mesmo artigo na iteração atual.

    Para artigos compartilhando o mesmo DOI normalizado (ou mesmo título normalizado),
    define NUM_DOCENTES como max(maior NUM_DOCENTES calculado nas cópias do artigo,
    número de docentes candidatos distintos que possuem o artigo nesta iteração).
    """
    if artigos_na_faixa_de_anos.empty:
        return artigos_na_faixa_de_anos
    df = artigos_na_faixa_de_anos.copy()
    dois = df['DOI'].to_list() if 'DOI' in df.columns else [''] * len(df)
    titles = df['TITLE'].to_list()
    chaves = [_chave_artigo(d, t) for d, t in zip(dois, titles)]
    df['_CHAVE_ART'] = chaves

    nd_reconciliado = df['NUM_DOCENTES'].to_list()
    for chave, grupo in df.groupby('_CHAVE_ART'):
        if chave in ('DOI::', 'TITLE::') or len(grupo) <= 1:
            continue
        nd_max_calc = int(grupo['NUM_DOCENTES'].max())
        nd_docentes_distintos = int(grupo['ID'].nunique())
        nd_final = max(nd_max_calc, nd_docentes_distintos)
        for idx in grupo.index:
            nd_reconciliado[idx] = nd_final

    df['NUM_DOCENTES'] = nd_reconciliado
    return df.drop(columns=['_CHAVE_ART'])


def get_artigos_faixa_anos_com_duplicados(id_docentes_a_remover, lsyear_limits):
    # =========================================================
    # Busca todos os artigos publicados na faixa de anos especificada
    # no arquivo de configuração de entrada (config_tk.txt)
    # artigos publicados por mais de um docente aparecerão em duplicata
    # =========================================================
    df = pd.read_csv(
        './csv_producao/papers_all.csv',
        header=0,
        dtype=str,
        encoding='ISO-8859-1',
    )

    # Remove os artigos dos docentes na lista de ids a remover
    df = df.drop(df[df['ID'].isin(id_docentes_a_remover)].index)

    # Filtra os artigos dos anos da faixa
    df['YEAR'] = [int(yy) for yy in df['YEAR'].to_list()]
    df = df[(df['YEAR'] >= lsyear_limits[0]) & (df['YEAR'] <= lsyear_limits[1])]
    df.reset_index(inplace=True, drop=True)

    # Regulariza os nomes dos autores
    df['AUTHOR'] = df['AUTHOR'].apply(ac.regulariza)
    df['AUTHOR'] = df['AUTHOR'].apply(eval)

    # Remove duplicados da lista de autores
    listaautores = df['AUTHOR'].to_list()
    for i in range(len(listaautores)):
        autoresartigo = listaautores[i]
        listaautores[i] = list(OrderedDict.fromkeys(autoresartigo))
    df['AUTHOR'] = listaautores

    # Remove artigos duplicados no Lattes de um mesmo docente (mesmo DOI ou título)
    df = _deduplica_artigos_intra_docente(df)

    return df


def get_patentes_faixa_anos_com_duplicados(id_docentes_a_remover, lsyear_limits):
    # =========================================================
    # Busca todas as patentes concedidas na faixa de anos especificada
    # no arquivo de configuração de entrada (config_tk.txt)
    # Patentes com mais de um docente autor aparecerão em duplicata
    # =========================================================
    df = pd.read_csv(
        './csv_producao/patents_all.csv',
        header=0,
        dtype=str,
        keep_default_na=False,
    )

    # Remove as patentes dos docentes na lista de ids a remover
    df = df.drop(df[df['ID'].isin(id_docentes_a_remover)].index)

    # Filtra as patentes concedidas nos anos da faixa
    df['YEAR'] = [extrai_ano_data_string_sem_barras(yy) for yy in df['CON_DAY'].to_list()]
    df = df[(df['YEAR'] >= lsyear_limits[0]) & (df['YEAR'] <= lsyear_limits[1])]
    df.reset_index(inplace=True, drop=True)

    # Regulariza os nomes dos autores
    df['AUTHOR'] = df['AUTHOR'].apply(ac.regulariza)
    df['AUTHOR'] = df['AUTHOR'].apply(eval)

    # Remove duplicados da lista de autores
    listaautores = df['AUTHOR'].to_list()
    for i in range(len(listaautores)):
        autoresartigo = listaautores[i]
        listaautores[i] = list(OrderedDict.fromkeys(autoresartigo))
    df['AUTHOR'] = listaautores

    # Remove artigos duplicados no Lattes de um mesmo docente (mesmo DOI ou título)
    df = _deduplica_artigos_intra_docente(df)

    return df


def get_livros_faixa_anos_com_duplicados(id_docentes_a_remover, lsyear_limits):
    # =========================================================
    # Busca todos os livros publicados na faixa de anos especificada
    # no arquivo de configuração de entrada (config_tk.txt)
    # Livros com mais de um docente autor aparecerão em duplicata
    # =========================================================
    df = pd.read_csv(
        './csv_producao/books_all.csv',
        header=0,
        dtype=str,
        keep_default_na=False,
    )

    # Remove os livros dos docentes na lista de ids a remover
    df = df.drop(df[df['ID'].isin(id_docentes_a_remover)].index)

    # Filtra os livros publicados nos anos da faixa (lida do arquivo config_tk.txt)
    df['YEAR'] = [int(yy) for yy in df['YEAR'].to_list()]
    df = df[(df['YEAR'] >= lsyear_limits[0]) & (df['YEAR'] <= lsyear_limits[1])]
    df.reset_index(inplace=True, drop=True)

    # Regulariza os nomes dos autores
    df['AUTHOR'] = df['AUTHOR'].apply(ac.regulariza)
    df['AUTHOR'] = df['AUTHOR'].apply(eval)

    # Remove duplicados da lista de autores
    listaautores = df['AUTHOR'].to_list()
    for i in range(len(listaautores)):
        autoresartigo = listaautores[i]
        listaautores[i] = list(OrderedDict.fromkeys(autoresartigo))
    df['AUTHOR'] = listaautores

    # Remove artigos duplicados no Lattes de um mesmo docente (mesmo DOI ou título)
    df = _deduplica_artigos_intra_docente(df)

    return df


def conta_docentes_publicacao(ARTIGO_TABELA_AUTORES, docente_tabela):
    # ====================================================
    # Conta o número de autores que são docentes em cada
    # publicação (artigo ou patente)
    # ====================================================
    CONTAGEM_DOCENTES = []
    for i in range(len(ARTIGO_TABELA_AUTORES[0])):
        lista_autores_sobrenome = ARTIGO_TABELA_AUTORES[1][i]
        lista_autores_prenome = ARTIGO_TABELA_AUTORES[0][i]
        contagem_docentes = 0
        for j in range(len(lista_autores_sobrenome)):
            if lista_autores_sobrenome[j] in docente_tabela[1]:
                count = docente_tabela[1].count(lista_autores_sobrenome[j])
                k = -1
                for _ in range(count):
                    k = docente_tabela[1].index(lista_autores_sobrenome[j], k + 1)
                    if lista_autores_prenome[j] == docente_tabela[0][k]:
                        contagem_docentes += 1
                        break
                    elif (
                        lista_autores_prenome[j][0] == docente_tabela[0][k][0]
                        and len(lista_autores_prenome[j]) == 1
                    ):
                        contagem_docentes += 1
                        break
                    elif (
                        lista_autores_prenome[j][0] == docente_tabela[0][k][0]
                        and len(lista_autores_prenome[j]) > 1
                        and lista_autores_prenome[j][1] == '.'
                    ):
                        contagem_docentes += 1
                        break
        CONTAGEM_DOCENTES.append(contagem_docentes)
    return CONTAGEM_DOCENTES


def atualiza_jcr_artigos(artigos_na_faixa_de_anos, mapa_jcr, jcr_minimo=1.5):
    """Atualiza a coluna JCR com base na tabela normalizada e marca artigos contabilizados."""
    jcr_atualizado = []
    for issn in artigos_na_faixa_de_anos['ISSN'].to_list():
        issn_norm = normaliza_issn(issn)
        jcr_atualizado.append(mapa_jcr.get(issn_norm, -99.0))
    artigos_na_faixa_de_anos['JCR'] = jcr_atualizado
    artigos_na_faixa_de_anos['CONTABILIZADO'] = [j >= jcr_minimo for j in jcr_atualizado]
    return artigos_na_faixa_de_anos


def _carrega_comentarios_sem_jcr(comentarios_file):
    """Carrega base curada de comentários de periódicos sem JCR (ISSN -> dict)."""
    comentarios_map = OrderedDict()
    if not comentarios_file or not os.path.isfile(comentarios_file):
        return comentarios_map

    df_com = pd.read_csv(
        comentarios_file,
        dtype=str,
        keep_default_na=False,
        encoding='utf-8-sig',
    )
    col_map = {str(c).strip().upper(): c for c in df_com.columns}
    issn_col = col_map.get('ISSN')
    issn_l_col = col_map.get('ISSN_L')
    com_col = col_map.get('COMENTARIO') or col_map.get('COMENTARIOS') or col_map.get('COMENTÁRIOS')
    journal_col = col_map.get('JOURNAL')
    origem_col = col_map.get('ORIGEM')
    if not issn_col or not com_col:
        return comentarios_map

    for _, row in df_com.iterrows():
        issn_norm = normaliza_issn(row[issn_col])
        if not issn_norm:
            continue
        issn_l_norm = normaliza_issn(row[issn_l_col]) if issn_l_col else ''
        comentarios_map[issn_norm] = {
            'ISSN': issn_norm,
            'ISSN_L': issn_l_norm or issn_norm,
            'JOURNAL': str(row[journal_col]).strip() if journal_col else '',
            'COMENTARIO': str(row[com_col]).strip(),
            'ORIGEM': str(row[origem_col]).strip() if origem_col else 'Manual',
        }
    return comentarios_map


def _salva_comentarios_sem_jcr(comentarios_map, comentarios_file):
    """Persiste a base de comentários de periódicos sem JCR em CSV."""
    if not comentarios_file:
        return
    parent = os.path.dirname(comentarios_file)
    if parent:
        os.makedirs(parent, exist_ok=True)
    df_out = pd.DataFrame(
        list(comentarios_map.values()),
        columns=['ISSN', 'ISSN_L', 'JOURNAL', 'COMENTARIO', 'ORIGEM'],
    )
    df_out.to_csv(comentarios_file, index=False, encoding='utf-8-sig')


def _consulta_openalex_issn(issn_8dig, timeout=8):
    """Consulta a API pública OpenAlex por ISSN. Retorna (dados_dict | None, status)."""
    if len(issn_8dig) != 8:
        return None, 'not_found'
    issn_fmt = f"{issn_8dig[:4]}-{issn_8dig[4:]}"
    url = f"https://api.openalex.org/sources/issn:{issn_fmt}"
    req = urllib.request.Request(
        url,
        headers={'User-Agent': 'PPGEE-Lucy/1.0 (https://github.com/rencmbr/PPGEE-Lucy)'},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data, 'ok'
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, 'not_found'
        return None, 'error'
    except Exception:
        return None, 'error'


def _monta_comentario_openalex(issn_8dig, data, status, mapa_jcr, comentarios_map):
    """Monta comentário curto a partir da resposta do OpenAlex e bases coletadas.

    Retorna (comentario, origem, salvar_no_csv).
    """
    if status == 'error':
        return "Sem comentário (falha na consulta OpenAlex)", 'Local', False

    if status == 'not_found' or not data:
        return "Não encontrado no OpenAlex nem no JCR exportado", 'OpenAlex', True

    # 1. Verifica ISSNs alternativos retornados pelo OpenAlex
    issns_vinculados = []
    for raw in (data.get('issn') or []) + ([data.get('issn_l')] if data.get('issn_l') else []):
        n = normaliza_issn(raw)
        if len(n) == 8 and n != issn_8dig and n not in issns_vinculados:
            issns_vinculados.append(n)

    # 1a. Se algum ISSN vinculado já tem comentário curado, reaproveita
    for alt in issns_vinculados:
        if alt in comentarios_map and comentarios_map[alt].get('COMENTARIO'):
            return comentarios_map[alt]['COMENTARIO'], 'OpenAlex', True

    # 1b. Se algum ISSN vinculado existe no JCR atual com valor válido, sinaliza
    for alt in issns_vinculados:
        jcr_alt = mapa_jcr.get(alt, -99.0)
        if jcr_alt > 0:
            alt_fmt = f"{alt[:4]}-{alt[4:]}"
            return (
                f"ISSN alternativo {alt_fmt} possui JCR {jcr_alt:.2f} no CSV",
                'OpenAlex',
                True,
            )

    # 2. Monta resumo curto com país, tipo e editora
    country = (data.get('country_code') or '').strip().upper()
    publisher = (data.get('host_organization_name') or '').strip()
    source_type = (data.get('type') or 'journal').strip().lower()

    tipo_map = {
        'conference': 'Anais/Conferência',
        'book series': 'Série de livros',
        'repository': 'Repositório/Preprint',
        'ebook platform': 'Livro/E-book',
        'metadata': 'Metadados',
    }
    tipo_txt = tipo_map.get(source_type, '')

    if tipo_txt:
        detalhes = ', '.join(x for x in (country, publisher) if x)
        extra = f" ({detalhes})" if detalhes else ""
        return f"{tipo_txt}{extra} — sem JCR", 'OpenAlex', True

    if country == 'BR':
        return "Brasileira sem JCR no CSV", 'OpenAlex', True

    detalhes = ', '.join(x for x in (country, publisher) if x)
    if detalhes:
        return f"Internacional ({detalhes}) — sem JCR no CSV", 'OpenAlex', True
    return "Sem JCR no CSV", 'OpenAlex', True


def gera_planilha_periodicos_sem_jcr(
    artigos_na_faixa_de_anos,
    mapa_jcr,
    filepath,
    comentarios_file='./ppgee_data/periodicos_sem_jcr_comentarios.csv',
    consultar_openalex=True,
):
    """Gera planilha .xlsx listando periódicos com publicações no período sem JCR válido (unificando ISSN impresso/eletrônico)."""
    sem_jcr = artigos_na_faixa_de_anos[artigos_na_faixa_de_anos['JCR'] == -99.0].copy()
    colunas = [
        'ISSN',
        'JOURNAL',
        'SITUACAO_JCR',
        'PUBS_DOCENTES',
        'ARTIGOS_UNICOS',
        'COMENTARIOS',
    ]

    if sem_jcr.empty:
        pd.DataFrame(columns=colunas).to_excel(filepath, index=False)
        return

    sem_jcr['ISSN_NORM'] = sem_jcr['ISSN'].apply(normaliza_issn)
    sem_jcr['TITLE_NORM'] = sem_jcr['TITLE'].apply(_normaliza_texto_chave)
    sem_jcr['SITUACAO_JCR'] = sem_jcr['ISSN_NORM'].apply(
        lambda x: 'No CSV com JCR=-99'
        if x in mapa_jcr
        else ('ISSN vazio' if x == '' else 'Ausente no CSV')
    )

    comentarios_map = _carrega_comentarios_sem_jcr(comentarios_file)
    novos_adicionados = 0
    cache_sessao = {}

    # Resolve comentários e ISSN_L para cada ISSN distinto antes de unificar
    for issn in sem_jcr['ISSN_NORM'].unique().tolist():
        if not issn:
            continue
        if issn in comentarios_map and comentarios_map[issn].get('COMENTARIO'):
            continue
        if issn in cache_sessao:
            continue

        journal_ex = str(
            sem_jcr.loc[sem_jcr['ISSN_NORM'] == issn, 'JOURNAL'].iloc[0]
        ).strip()

        if consultar_openalex:
            data, status = _consulta_openalex_issn(issn)
            comentario, origem, salvar = _monta_comentario_openalex(
                issn, data, status, mapa_jcr, comentarios_map
            )
            issn_l = normaliza_issn(data.get('issn_l')) if (data and data.get('issn_l')) else issn
            cache_sessao[issn] = (comentario, issn_l)
            if salvar:
                comentarios_map[issn] = {
                    'ISSN': issn,
                    'ISSN_L': issn_l or issn,
                    'JOURNAL': journal_ex,
                    'COMENTARIO': comentario,
                    'ORIGEM': origem,
                }
                novos_adicionados += 1
        else:
            cache_sessao[issn] = ('', issn)

    if novos_adicionados > 0 and comentarios_file:
        _salva_comentarios_sem_jcr(comentarios_map, comentarios_file)
        print(
            f"Base de comentários atualizada: +{novos_adicionados} periódico(s) "
            f"salvo(s) em '{comentarios_file}'."
        )

    chaves = []
    comentarios_linhas = []
    for issn, journal in zip(sem_jcr['ISSN_NORM'], sem_jcr['JOURNAL']):
        if not issn:
            chaves.append('SEM_ISSN::' + _normaliza_texto_chave(journal))
            comentarios_linhas.append('ISSN não informado no Lattes')
        elif issn in comentarios_map:
            info = comentarios_map[issn]
            chaves.append(info.get('ISSN_L') or issn)
            comentarios_linhas.append(info.get('COMENTARIO', ''))
        elif issn in cache_sessao:
            com, issn_l = cache_sessao[issn]
            chaves.append(issn_l or issn)
            comentarios_linhas.append(com)
        else:
            chaves.append(issn)
            comentarios_linhas.append('')

    sem_jcr['CHAVE_PERIODICO'] = chaves
    sem_jcr['COMENTARIOS'] = comentarios_linhas

    df_sem_jcr = (
        sem_jcr.groupby(['CHAVE_PERIODICO', 'SITUACAO_JCR'], dropna=False)
        .agg(
            ISSN=('ISSN_NORM', lambda s: ' / '.join(sorted({x for x in s if x}))),
            JOURNAL=('JOURNAL', lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0]),
            PUBS_DOCENTES=('TITLE', 'count'),
            ARTIGOS_UNICOS=('TITLE_NORM', 'nunique'),
            COMENTARIOS=('COMENTARIOS', lambda s: next((x for x in s if x), '')),
        )
        .reset_index()
        .sort_values(by=['PUBS_DOCENTES', 'JOURNAL'], ascending=[False, True])
        .reset_index(drop=True)
    )
    df_sem_jcr[colunas].to_excel(filepath, index=False)


def _normaliza_texto_chave(texto):
    """Normaliza título/nome de periódico para deduplicação (sem acentos, maiúsculas e espaços simples)."""
    if pd.isna(texto):
        return ''
    s = unicodedata.normalize('NFKD', str(texto)).encode('ascii', 'ignore').decode('ascii')
    return re.sub(r'\s+', ' ', re.sub(r'[^A-Z0-9]+', ' ', s.upper())).strip()


def gera_planilha_periodicos_jcr_inferior(
    artigos_na_faixa_de_anos,
    jcr_minimo,
    filepath,
    mapa_jcr_meta=None,
):
    """Gera planilha .xlsx listando periódicos com JCR cadastrado mas inferior ao limiar (unificados por periódico)."""
    jcr_baixo = artigos_na_faixa_de_anos[
        (artigos_na_faixa_de_anos['JCR'] != -99.0)
        & (artigos_na_faixa_de_anos['JCR'] < jcr_minimo)
    ].copy()
    colunas = ['ISSN', 'JOURNAL', 'JCR', 'PUBS_DOCENTES', 'ARTIGOS_UNICOS']

    if jcr_baixo.empty:
        pd.DataFrame(columns=colunas).to_excel(filepath, index=False)
        return

    jcr_baixo['ISSN_NORM'] = jcr_baixo['ISSN'].apply(normaliza_issn)
    jcr_baixo['TITLE_NORM'] = jcr_baixo['TITLE'].apply(_normaliza_texto_chave)

    chaves = []
    nomes_canonicos = []
    for issn_norm, journal in zip(jcr_baixo['ISSN_NORM'], jcr_baixo['JOURNAL']):
        meta = mapa_jcr_meta.get(issn_norm) if mapa_jcr_meta else None
        if meta and meta.get('CHAVE'):
            chaves.append(meta['CHAVE'])
            nomes_canonicos.append(meta.get('JOURNAL') or str(journal).strip())
        else:
            chaves.append(_normaliza_texto_chave(journal) or issn_norm)
            nomes_canonicos.append(str(journal).strip())

    jcr_baixo['CHAVE_PERIODICO'] = chaves
    jcr_baixo['JOURNAL_CANON'] = nomes_canonicos

    df_jcr_baixo = (
        jcr_baixo.groupby(['CHAVE_PERIODICO', 'JCR'], dropna=False)
        .agg(
            ISSN=('ISSN_NORM', lambda s: ' / '.join(sorted({x for x in s if x}))),
            JOURNAL=('JOURNAL_CANON', lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0]),
            PUBS_DOCENTES=('TITLE', 'count'),
            ARTIGOS_UNICOS=('TITLE_NORM', 'nunique'),
        )
        .reset_index()
        .sort_values(by=['PUBS_DOCENTES', 'JCR', 'JOURNAL'], ascending=[False, False, True])
        .reset_index(drop=True)
    )
    df_jcr_baixo[colunas].to_excel(filepath, index=False)


def compute_pd_artigos(artigos_na_faixa_de_anos, df_docentes, jcr_minimo=1.5):
    """Calcula a parcela do índice pd proveniente de artigos com JCR >= jcr_minimo (Art. 2°, item 1)."""
    pd_list = []
    for doc_id in df_docentes['ID'].to_list():
        pd_docente = Fraction(0, 1)
        resultado = artigos_na_faixa_de_anos['ID'] == doc_id
        num_docentes_artigo = artigos_na_faixa_de_anos.loc[resultado, 'NUM_DOCENTES'].to_list()
        jcr_artigo = artigos_na_faixa_de_anos.loc[resultado, 'JCR'].to_list()
        for jcr, nd in zip(jcr_artigo, num_docentes_artigo):
            if float(jcr) >= jcr_minimo and nd > 0:
                pd_docente += Fraction(1, int(nd))
        pd_list.append(pd_docente)
    return pd_list


def compute_pd_patentes(patentes_na_faixa_de_anos, df_docentes):
    """Calcula a parcela do índice pd proveniente de patentes concedidas (Art. 2°, item 2)."""
    pd_list = []
    for doc_id in df_docentes['ID'].to_list():
        pd_docente = Fraction(0, 1)
        resultado = patentes_na_faixa_de_anos['ID'] == doc_id
        num_docentes_patente = patentes_na_faixa_de_anos.loc[resultado, 'NUM_DOCENTES'].to_list()
        for nd in num_docentes_patente:
            if nd > 0:
                pd_docente += Fraction(1, int(nd))
        pd_list.append(pd_docente)
    return pd_list


def remove_docentes_inferior(df_docentes, id_docentes_remover, pd_inferior, ja_removidos):
    """Remove os docentes com índice pd <= pd_inferior (Art. 5°, passo 4)."""
    df_docentes.reset_index(inplace=True, drop=True)
    remover = list(df_docentes['PD'] <= pd_inferior)
    a_remover = df_docentes.loc[remover]
    print('Docentes a remover com pd inferior ou igual a ', pd_inferior)
    print(a_remover)
    remov = pd.concat([a_remover, ja_removidos], ignore_index=True)
    for doc_id in a_remover['ID'].to_list():
        id_docentes_remover.append(doc_id)
    return id_docentes_remover, remov


def credenciamento_ppgee(
    jcr_file='./jcr_qualis/jcr_2025',
    jcr_minimo=1.5,
    pd_limite=2.0,
    comentarios_file='./ppgee_data/periodicos_sem_jcr_comentarios.csv',
    consultar_openalex=True,
):
    # ===========================================================================
    # Computa o índice pd para o credenciamento docente no PPGEE conforme a
    # Resolução 01/2026 a partir dos dados dos currículos Lattes.
    # ===========================================================================

    pd_inferior = 0.0
    iter_idx = 0
    dir_base = 'ppgee_out/credenciamento/'
    os.makedirs(dir_base, exist_ok=True)
    lsyear_limits = yearlimit_forfilter()

    # Carrega a tabela JCR normalizada e metadados canônicos (ISSN/eISSN + nome oficial)
    mapa_jcr, mapa_jcr_meta = carrega_tabela_jcr_com_metadados(jcr_file)

    # Remove arquivos .xlsx antigos no diretório de credenciamento
    for ff in glob.glob(dir_base + '*.xlsx'):
        try:
            os.remove(ff)
        except OSError as e:
            print('Error: %s : %s' % (ff, e.strerror))

    # Gera planilha com as categorias presentes nos CSVs de JCR utilizados
    gera_planilha_categorias_jcr(jcr_file, dir_base + 'categorias_jcr.xlsx')

    # Lista com os identificadores Lattes dos docentes removidos nas iterações
    # até que todos os docentes restantes tenham pd >= pd_limite (limiar = 2)
    id_docentes_remover = []
    ja_removidos = pd.DataFrame()

    while pd_inferior < pd_limite:
        docentes, df_docentes = ac.tabela_docentes_autores(id_docentes_remover)
        if df_docentes.empty:
            break

        artigos_na_faixa_de_anos = get_artigos_faixa_anos_com_duplicados(
            id_docentes_remover, lsyear_limits
        )
        artigos_na_faixa_de_anos = atualiza_jcr_artigos(
            artigos_na_faixa_de_anos, mapa_jcr, jcr_minimo=jcr_minimo
        )

        if iter_idx == 0:
            gera_planilha_periodicos_sem_jcr(
                artigos_na_faixa_de_anos,
                mapa_jcr,
                dir_base + 'periodicos_sem_jcr.xlsx',
                comentarios_file=comentarios_file,
                consultar_openalex=consultar_openalex,
            )
            gera_planilha_periodicos_jcr_inferior(
                artigos_na_faixa_de_anos,
                jcr_minimo,
                dir_base + 'periodicos_jcr_inferior.xlsx',
                mapa_jcr_meta=mapa_jcr_meta,
            )

        patentes_na_faixa_de_anos = get_patentes_faixa_anos_com_duplicados(
            id_docentes_remover, lsyear_limits
        )

        # Regulariza os autores dos artigos e patentes
        ARTIGO_TABELA_AUTORES = ac.regulariza_autores(
            artigos_na_faixa_de_anos['AUTHOR'].to_list()
        )
        PATENTE_TABELA_AUTORES = ac.regulariza_autores(
            patentes_na_faixa_de_anos['AUTHOR'].to_list()
        )

        # Conta o número de docentes candidatos autores por artigo e por patente (nd_i)
        artigos_na_faixa_de_anos['NUM_DOCENTES'] = conta_docentes_publicacao(
            ARTIGO_TABELA_AUTORES, docentes
        )
        artigos_na_faixa_de_anos = reconcilia_num_docentes_artigos(
            artigos_na_faixa_de_anos
        )
        patentes_na_faixa_de_anos['NUM_DOCENTES'] = conta_docentes_publicacao(
            PATENTE_TABELA_AUTORES, docentes
        )

        # Calcula o índice pd (artigos com JCR >= 1.5, patentes concedidas e total)
        pd_artigos = compute_pd_artigos(
            artigos_na_faixa_de_anos, df_docentes, jcr_minimo=jcr_minimo
        )
        pd_patentes = compute_pd_patentes(patentes_na_faixa_de_anos, df_docentes)
        pd_total = [float(ea + ep) for ea, ep in zip(pd_artigos, pd_patentes)]

        df_docentes['PD'] = pd_total
        df_docentes['PD_ARTIGOS'] = [float(ea) for ea in pd_artigos]
        df_docentes['PD_PATENTES'] = [float(ep) for ep in pd_patentes]

        # Armazena os resultados da iteração nos .xlsx de saída
        artigos_na_faixa_de_anos.sort_values(
            by=['FULL_NAME', 'YEAR', 'JCR'], ascending=[True, True, False], inplace=True
        )
        fileartigos = dir_base + 'artigos' + str(iter_idx) + '.xlsx'
        usecols_art = [
            'FULL_NAME',
            'TITLE',
            'YEAR',
            'DOI',
            'JOURNAL',
            'ISSN',
            'JCR',
            'CONTABILIZADO',
            'NUM_DOCENTES',
            'AUTHOR',
        ]
        artigos_na_faixa_de_anos.to_excel(fileartigos, columns=usecols_art)

        df_docentes.sort_values(by='PD', inplace=True, ascending=False)
        filedocentes = dir_base + 'docentes' + str(iter_idx) + '.xlsx'
        df_docentes.to_excel(filedocentes)

        patentes_na_faixa_de_anos.sort_values(by=['FULL_NAME', 'YEAR'], inplace=True)
        filepatentes = dir_base + 'patentes' + str(iter_idx) + '.xlsx'
        usecols_pat = [
            'FULL_NAME',
            'TITLE',
            'COUNTRY',
            'YEAR',
            'DEP_DAY',
            'CON_DAY',
            'NUM_DOCENTES',
            'AUTHOR',
        ]
        patentes_na_faixa_de_anos.to_excel(filepatentes, columns=usecols_pat)

        # Passo 4 e 5 do Art. 5°: remove docentes com menor pd se menor que o limiar
        pd_inferior = df_docentes['PD'].min()
        if pd_inferior >= pd_limite:
            break
        id_docentes_remover, ja_removidos = remove_docentes_inferior(
            df_docentes, id_docentes_remover, pd_inferior, ja_removidos
        )
        iter_idx += 1

    if not ja_removidos.empty:
        ja_removidos.sort_values(by='PD', inplace=True, ascending=False)
    fileremovidos = dir_base + 'docentes_colaboradores.xlsx'
    ja_removidos.to_excel(fileremovidos)
