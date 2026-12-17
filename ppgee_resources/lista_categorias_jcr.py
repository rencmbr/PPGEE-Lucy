"""Lista as categorias JCR presentes nos cabeçalhos (e coluna Category) dos CSVs da Clarivate."""

import glob
import os
import re
import sys

import pandas as pd


def extrai_categorias_cabecalho(filepath):
    """Extrai a lista de categorias da linha 'Selected Categories:' do cabeçalho Clarivate."""
    with open(filepath, 'r', encoding='utf-8-sig', errors='replace') as f:
        first_line = f.readline().strip()

    match = re.search(
        r'Selected Categories:\s*(.+?)(?:\s+Selected Editions:|\s+Selected JCR Year:|$)',
        first_line,
        flags=re.IGNORECASE,
    )
    if not match:
        return None

    raw = match.group(1).strip().strip('"')
    if raw.upper() == 'MULTIPLE':
        return 'MULTIPLE'
    return [cat.strip() for cat in raw.split(';') if cat.strip()]


def extrai_categorias_coluna(filepath):
    """Fallback: lê os valores únicos da coluna 'Category' quando o cabeçalho indica 'Multiple'."""
    header_idx = 0
    with open(filepath, 'r', encoding='utf-8-sig', errors='replace') as f:
        for idx in range(20):
            line = f.readline()
            if 'ISSN' in line.upper() and 'CATEGORY' in line.upper():
                header_idx = idx
                break

    df = pd.read_csv(
        filepath,
        skiprows=header_idx,
        header=0,
        index_col=False,
        dtype=str,
        encoding='utf-8-sig',
        encoding_errors='replace',
        low_memory=False,
    )
    cat_col = next((c for c in df.columns if str(c).strip().upper() == 'CATEGORY'), None)
    if cat_col is None:
        return []
    cats = (
        df[cat_col]
        .dropna()
        .astype(str)
        .str.strip()
        .loc[lambda s: (s != '') & (s.str.upper() != 'N/A')]
        .unique()
        .tolist()
    )
    return sorted(cats)


def coleta_categorias_jcr(jcr_source='./jcr_qualis/jcr_2025'):
    """Coleta categorias por arquivo e de forma consolidada a partir de uma pasta ou arquivo CSV."""
    if os.path.isdir(jcr_source):
        arquivos = sorted(glob.glob(os.path.join(jcr_source, '*.csv')))
    elif os.path.isfile(jcr_source) and jcr_source.lower().endswith('.csv'):
        arquivos = [jcr_source]
    else:
        arquivos = []

    linhas_por_arquivo = []
    cat_para_arquivos = {}

    for arq in arquivos:
        nome = os.path.basename(arq)
        cats = extrai_categorias_cabecalho(arq)
        if cats is None:
            # Ignora arquivos complementares/avulsos (ex.: jcr_complementar_auditoria.csv)
            # que não representam uma exportação completa de categorias da Clarivate.
            continue
        if cats == 'MULTIPLE':
            cats = extrai_categorias_coluna(arq)
            origem = 'coluna Category (cabeçalho = Multiple)'
        else:
            origem = 'cabeçalho'

        for c in sorted(cats):
            linhas_por_arquivo.append(
                {'ARQUIVO': nome, 'ORIGEM': origem, 'CATEGORIA': c}
            )
            cat_para_arquivos.setdefault(c, []).append(nome)

    linhas_consolidadas = [
        {
            'CATEGORIA': cat,
            'QTD_ARQUIVOS': len(arqs),
            'ARQUIVOS': '; '.join(arqs),
        }
        for cat, arqs in sorted(cat_para_arquivos.items())
    ]
    return linhas_consolidadas, linhas_por_arquivo


def gera_planilha_categorias_jcr(jcr_source, filepath):
    """Gera planilha .xlsx com as categorias JCR consolidadas e detalhadas por arquivo."""
    linhas_consolidadas, linhas_por_arquivo = coleta_categorias_jcr(jcr_source)
    df_consolidadas = pd.DataFrame(
        linhas_consolidadas, columns=['CATEGORIA', 'QTD_ARQUIVOS', 'ARQUIVOS']
    )
    df_por_arquivo = pd.DataFrame(
        linhas_por_arquivo, columns=['ARQUIVO', 'ORIGEM', 'CATEGORIA']
    )
    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        df_consolidadas.to_excel(writer, sheet_name='Categorias_Consolidadas', index=False)
        df_por_arquivo.to_excel(writer, sheet_name='Por_Arquivo', index=False)
    return df_consolidadas


def lista_categorias_jcr(pasta='./jcr_qualis/jcr_2025'):
    """Lista por arquivo e de forma consolidada as categorias usadas nos CSVs de JCR."""
    linhas_consolidadas, linhas_por_arquivo = coleta_categorias_jcr(pasta)
    if not linhas_por_arquivo:
        print(f"Nenhum arquivo CSV com categorias encontrado em '{pasta}'.")
        return []

    print(f"=== Categorias por arquivo em '{pasta}' ===\n")
    arquivos_agrupados = {}
    for row in linhas_por_arquivo:
        arquivos_agrupados.setdefault((row['ARQUIVO'], row['ORIGEM']), []).append(
            row['CATEGORIA']
        )
    for (nome, origem), cats in arquivos_agrupados.items():
        print(f"- {nome} [{origem}]:")
        for c in cats:
            print(f"    • {c}")
        print()

    consolidadas = [r['CATEGORIA'] for r in linhas_consolidadas]
    print(f"=== Lista consolidada ({len(consolidadas)} categorias distintas) ===")
    for i, cat in enumerate(consolidadas, 1):
        print(f"{i:2d}. {cat}")
    return consolidadas


if __name__ == '__main__':
    pasta_alvo = sys.argv[1] if len(sys.argv) > 1 else './jcr_qualis/jcr_2025'
    lista_categorias_jcr(pasta_alvo)
