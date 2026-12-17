"""Functions to clean titles and drop similar titles by means cosine similarity."""

import re
import unicodedata
import pandas as pd
import numpy as np
import nltk
import string
from sklearn.feature_extraction.text import CountVectorizer
import math
from nltk.cluster.util import cosine_distance
import scipy
nltk.download('stopwords')
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _normaliza_doi_uniq(doi):
    """Normaliza DOI para deduplicação (minúsculas, sem prefixo URL)."""
    if pd.isna(doi):
        return ''
    s = str(doi).strip().lower()
    s = re.sub(r'^https?://(dx\.)?doi\.org/', '', s)
    if s in ('', 'vazio', 'nan', 'none'):
        return ''
    return s


def clean_titles(dfdata, col_var):
    """
    Return a list. Pass to lower case, normalize accents/punctuation to spaces,
    and remove portuguese stop words.

    Keyword arguments:
    dfdata is a pandas data frame with productions.
    col_var is a string with the productions's column name
    """
    lstitles = dfdata[col_var].to_list()
    stopwords = set(nltk.corpus.stopwords.words('portuguese'))
    lstitles_clean = []
    for text in lstitles:
        if pd.isna(text):
            lstitles_clean.append('')
            continue
        s = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('ascii').lower()
        # Substitui pontuação e caracteres não alfanuméricos por espaço (evita colar palavras como PMSG-Based -> pmsgbased)
        s = re.sub(r'[^a-z0-9]+', ' ', s).strip()
        palavras = [p for p in s.split() if p not in stopwords]
        lstitles_clean.append(' '.join(palavras))
    return lstitles_clean


def drop_similar_rows(df, column, threshold):
    """
    Define a function to drop duplicate/similar rows by normalized DOI (when
    available) and cosine similarity threshold over cleaned titles.
    """
    lstitles_clean = clean_titles(df, column)
    dfdata = (
        df
        .assign(ID_X=np.arange(0, len(df)))
        .assign(TEXT_CLEAN=lstitles_clean)
        .sort_values(['ORDER_OK', 'YEAR'], axis=0)
        .reset_index(drop=True)
        )

    # 1. Deduplicação exata por DOI normalizado (quando a coluna DOI existir)
    if 'DOI' in dfdata.columns:
        dois_norm = dfdata['DOI'].apply(_normaliza_doi_uniq)
        seen_dois = set()
        keep_mask = []
        for d in dois_norm:
            if d and d in seen_dois:
                keep_mask.append(False)
            else:
                if d:
                    seen_dois.add(d)
                keep_mask.append(True)
        dfdata = dfdata.loc[keep_mask].reset_index(drop=True)

    if len(dfdata) <= 1:
        return dfdata

    # 2. Deduplicação por similaridade de cosseno (TF-IDF) sobre títulos limpos
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(dfdata['TEXT_CLEAN'])
    cosine_sim = cosine_similarity(tfidf_matrix)
    to_drop = set()
    for i in range(len(cosine_sim)):
        if i in to_drop:
            continue
        for j in range(i + 1, len(cosine_sim)):
            if cosine_sim[i, j] > threshold:
                to_drop.add(j)
    dfdata = dfdata.drop(list(to_drop)).reset_index(drop=True)
    return dfdata


def get_uniq_titles(dfdata, col_var, n, m, cosine_threshold):
    """
    Return a pandas data frame. Drop similar titles by means cosine similarity.

    Keyword arguments:
    dfdata is a pandas data frame with productions.
    col_var is a string with the productions's column name.
    cosine_threshold is the cosine threshold.
    n and m are the range (min_n, max_n) for n_gramas Bigrama.
    """
    # add newl cols in dfdata, sort values to keep first author
    lstitles_clean = clean_titles(dfdata, col_var)
    dfdata = (
        dfdata
        .assign(ID_X=np.arange(0, len(dfdata)))
        .assign(TEXT_CLEAN=lstitles_clean)
        .sort_values(['ORDER_OK', 'YEAR'], axis=0)
        )
    dfdata_uniq = dfdata.copy()

    counter = 0
    while counter < len(dfdata_uniq):
        lsindex_rm = []
        lscosine = []
        text_a = dfdata_uniq[col_var].iloc[counter]
        # print(dfdata_uniq[col_var].iloc[counter])
        for idy in range(len(dfdata_uniq)):
            if dfdata_uniq['ID_X'].iloc[counter] != dfdata_uniq['ID_X'].iloc[idy]:
                text_b = dfdata_uniq[col_var].iloc[idy]
                # instancia o contador de n-gramas
                counts = CountVectorizer(analyzer='word', ngram_range=(n, m))
                vocab = counts.fit([text_a, text_b])
                # check if tokens are in both or neither titles
                check = counts.fit_transform([text_a, text_b])
                check_arr = check.toarray()
                # cosine_distance
                cosine_dist = 1 - scipy.spatial.distance.cosine(
                    check_arr[0], check_arr[1])
                if cosine_dist > cosine_threshold:
                    lscosine.append(cosine_dist)
                    lsindex_rm.append(idy)
        counter += 1
        # removing index
        if len(lsindex_rm) > 0:
            print('Unique, removing: {}'.format(dfdata_uniq['TITLE'].iloc[counter]))
            # print('Comprimento lsindex_rm: {}'.format(len(lsindex_rm)))
            print('Index to remove: {}'.format(lsindex_rm))
            index_to_rm = set(range(dfdata_uniq.shape[0])) - set(lsindex_rm)
            dfdata_uniq = dfdata_uniq.take(list(index_to_rm))
            dfdata_uniq = dfdata_uniq.reset_index(drop=True)
            lsindex_rm = []
            lscosine = []
            # dfdata_uniq = dfdata_uniq.drop(dfdata_uniq.index([lsindex_rm]))
    dfdata_uniq.sort_values(['ID', 'YEAR'], inplace=True)
    dfdata_uniq.reset_index(inplace=True, drop=True)
    return dfdata_uniq
