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
import os
import re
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
    """Converte um valor textual de JCR em float, corrigindo escala ×1000 do jcr_factor.csv."""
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
        if '.' in s:
            return float(s)
        v = float(s)
        # No jcr_factor.csv legado, valores com 3 casas decimais perderam o ponto
        # (ex.: 804 -> 0.804, 10387 -> 10.387), enquanto inteiros pequenos (ex.: 2, 54)
        # são valores reais.
        if v >= 100.0:
            return v / 1000.0
        return v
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


def _carrega_arquivo_jcr(filepath, mapa_jcr):
    """Lê um único arquivo CSV ou XLSX de JCR e consolida no dicionário mapa_jcr."""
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

    for _, row in df_jcr[issn_cols + [jcr_col]].iterrows():
        jcr_val = normaliza_jcr(row[jcr_col])
        for col in issn_cols:
            cell = row[col]
            if pd.isna(cell):
                continue
            for token in re.split(r'[,;\s]+', str(cell)):
                issn_norm = normaliza_issn(token)
                if len(issn_norm) == 8:
                    if issn_norm not in mapa_jcr or (mapa_jcr[issn_norm] == -99.0 and jcr_val != -99.0):
                        mapa_jcr[issn_norm] = jcr_val


def carrega_tabela_jcr(jcr_file='./jcr_qualis/jcr_2025'):
    """Carrega um arquivo (CSV/XLSX) ou todos os CSVs/XLSXs de uma pasta e retorna {ISSN_8DIG: float_jcr}."""
    mapa_jcr = {}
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
            _carrega_arquivo_jcr(arq, mapa_jcr)
        print(f"Carregados {len(arquivos)} arquivo(s) de JCR da pasta '{jcr_file}' ({len(mapa_jcr)} ISSNs indexados).")
    else:
        _carrega_arquivo_jcr(jcr_file, mapa_jcr)
    return mapa_jcr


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


def gera_planilha_periodicos_sem_jcr(artigos_na_faixa_de_anos, mapa_jcr, filepath):
    """Gera planilha .xlsx listando periódicos com publicações no período sem JCR válido."""
    sem_jcr = artigos_na_faixa_de_anos[artigos_na_faixa_de_anos['JCR'] == -99.0].copy()
    colunas = ['ISSN', 'JOURNAL', 'SITUACAO_JCR', 'PUBS_DOCENTES', 'ARTIGOS_UNICOS']

    if sem_jcr.empty:
        pd.DataFrame(columns=colunas).to_excel(filepath, index=False)
        return

    sem_jcr['ISSN_NORM'] = sem_jcr['ISSN'].apply(normaliza_issn)
    sem_jcr['SITUACAO_JCR'] = sem_jcr['ISSN_NORM'].apply(
        lambda x: 'No CSV com JCR=-99'
        if x in mapa_jcr
        else ('ISSN vazio' if x == '' else 'Ausente no CSV')
    )

    df_sem_jcr = (
        sem_jcr.groupby(['ISSN_NORM', 'JOURNAL', 'SITUACAO_JCR'], dropna=False)
        .agg(
            PUBS_DOCENTES=('TITLE', 'count'),
            ARTIGOS_UNICOS=('TITLE', 'nunique'),
        )
        .reset_index()
        .rename(columns={'ISSN_NORM': 'ISSN'})
        .sort_values(by=['PUBS_DOCENTES', 'JOURNAL'], ascending=[False, True])
    )
    df_sem_jcr[colunas].to_excel(filepath, index=False)


def gera_planilha_periodicos_jcr_inferior(artigos_na_faixa_de_anos, jcr_minimo, filepath):
    """Gera planilha .xlsx listando periódicos com JCR cadastrado mas inferior ao limiar."""
    jcr_baixo = artigos_na_faixa_de_anos[
        (artigos_na_faixa_de_anos['JCR'] != -99.0)
        & (artigos_na_faixa_de_anos['JCR'] < jcr_minimo)
    ].copy()
    colunas = ['ISSN', 'JOURNAL', 'JCR', 'PUBS_DOCENTES', 'ARTIGOS_UNICOS']

    if jcr_baixo.empty:
        pd.DataFrame(columns=colunas).to_excel(filepath, index=False)
        return

    jcr_baixo['ISSN_NORM'] = jcr_baixo['ISSN'].apply(normaliza_issn)
    df_jcr_baixo = (
        jcr_baixo.groupby(['ISSN_NORM', 'JOURNAL', 'JCR'], dropna=False)
        .agg(
            PUBS_DOCENTES=('TITLE', 'count'),
            ARTIGOS_UNICOS=('TITLE', 'nunique'),
        )
        .reset_index()
        .rename(columns={'ISSN_NORM': 'ISSN'})
        .sort_values(by=['PUBS_DOCENTES', 'JCR', 'JOURNAL'], ascending=[False, False, True])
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

    # Carrega a tabela JCR normalizada (ISSNs com 8 dígitos e escala decimal corrigida)
    mapa_jcr = carrega_tabela_jcr(jcr_file)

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
            )
            gera_planilha_periodicos_jcr_inferior(
                artigos_na_faixa_de_anos,
                jcr_minimo,
                dir_base + 'periodicos_jcr_inferior.xlsx',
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
