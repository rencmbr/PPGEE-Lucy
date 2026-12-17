# PPGEE-lucy

## Motivação:

O PPGEE-Lucy é um fork do `lucyLattes`[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.2591748.svg)](https://doi.org/10.5281/zenodo.2591748), O objetivo é adaptar o `lucylattes` às necessidades do Programa de Pós-Graduação em Engenharia Elétrica da UFMG (PPGEE-UFMG). Estamos desenvolvendo rotinas para:

- Classificação automática dos autores dos artigos gerados pela comunidade do PPGEE-UFMG em um determinado ano. Isto é importante para o preenchimento do relatório Sucupira, especialmente devido à necessidade de identificar se determinado autor é discente ou egresso do programa (PRONTO!);
- Geração automática de indicadores de produtividade, compatíveis com os utilizados pela área de Engenharias IV da CAPES, com a finalidade de auxílio na avaliação do desempenho do programa;
- Auxílio no processo de credenciamento/recredenciamento dos docentes do PPGEE-UFMG, gerando os indicadores utilizados (PRONTO!);
- Auxílio no processo de alocação de bolsas do PPGEE-UFMG, gerando os indicadores utilizados (PRONTO!)
- Detecção de anomalias nos dados do PPGEE-UFMG

## O que faz:

- Extração, compilação, e organização dos dados dos currículos da plataforma *Lattes* em planilhas, e geração de um relátório simplificado (funcionalidades herdadas do `lucyLattes`).
- Geração de planilhas com os dados organizados para auxiliar na avaliação do programa, credenciamento de docentes, alocação de bolsas e preenchimento correto do relatório Sucupira.

## Requisitos:
  
- Sistema operacional Linux ou Windows;
- Python 3.8 ou superior;
- Navegador (Firefox ou Chromium) para visualizar o relatório.

## Instalação no Linux

1. Faça o Download do PPGEE-Lucy. 
Download aqui: [https://github.com/rencmbr/PPGEE-Lucy/](https://github.com/rencmbr/PPGEE-Lucy/). Vá na opção "Code". Se você trabalha com o git, escolha a opção "Clone". Se não for este o caso, escolha a opção `.zip` para fazer o download dos arquivos.

2. Se a opção foi o .zip, descompacte o arquivo em um diretório de sua preferência. 

3. Copie os *curriculos Lattes* desejados no diretório `xml_zip`. NÃO altere o nome e nem o formato dos arquivos baixados, e *NÃO DESCOMPACTE OS ARQUIVOS*. O nome do arquivo é composto por *16* caracteres e a extensão `.zip`, e.g. `3275865819287843.zip`. Dentro de cada arquivo .zip existirá um arquivo denominado curriculo.xml.

**Python**

- Se não possuir *Python3*  ou superior instalado no *DEBIAN, UBUNTU ou derivados*:

```
sudo apt-get install python3
sudo apt-get install python3-pip
sudo apt-get install python3-tk
```
**Ambiente virtual python** (virtual environments) no Linux

Para saber mais sobre *ambiente virtual* em `Python`, clique aqui [https://docs.python.org/3/library/venv.html](https://docs.python.org/3/library/venv.html). O autor do `lucyLattes`, Rafael Tieppo, fez um post resumido sobre o assunto [AQUI](https://rafatieppo.github.io/post/2021_07_27_python_env/).

De forma resumida, sugiro a seguinte instalação do ambiente virtual:

1. Crie uma pasta (diretório) na pasta de instalação do PPGEE-Lucy com o nome .venv . Crie o ambiente virtual:

```
 mkdir .venv
 
 python3 -m venv .venv
 ```

2. Para ativar o ambiente virtual:

```
source .venv/bin/activate

(.venv) renato@renato-mint:~/my-lucylattes/ppgeelucy$  
```
note o (.venv) no início do "prompt" de comando, indicando que o ambiente virtual está ativado.

3. Para Desativar o ambiente virtual:

```
(.venv) renato@renato-mint:~/my-lucylattes/ppgeelucy$ deactivate
renato@renato-mint:~/my-lucylattes/ppgeelucy$ 
```
note que (.venv) no início do "prompt" de comando desapareceu, indicando que o ambiente virtual foi desativado.

**Pacotes Python**

Para instalar os pacotes python necessários, acesse o **Terminal**, ative o ambiente virtual e instale os pacotes que estão listados no arquivo `requirements_lucyLattes.txt`. Para isso, use o `pip`, executando o comando

```
pip install -r requirements_lucyLattes.txt
```

o que instalará os pacotes necessários no ambiente virtual. 
## Como executar o programa

Pelo terminal, com o **ambiente virtual ATIVADO**, acesse o diretório onde o PPGEE-Lucy foi instalado e digite:

```
python3 app_ppgeelucy.py
```

Se a instalação estiver correta, o programa iniciará sua execução e, ao seu final, gravará os dados de saída do PPGEE no diretório `ppgee_out` O relatório gerado pelo `lucylattes` original estará no diretório `relatorio`.

## Configurações:

1. As configurações originais para a execução do `lucylattes`estão no arquivo `config_tk.txt`. Estas configurações continuam a ser utilizadas pelo PPGEE-lucy e podem ser modificadas editando o arquivo. As linhas do arquivo devem ser mantidas na ordem em que se encontram e são as seguintes:
- ano inicial:2023
- ano final:2026
- qualis:qualis_todasareas_periodicos_2020.csv
- pg:Programa de Pós Graduação em Engenharia Elétrica - UFMG
- apagar csv_producao:0
- calcular indcapes:0
- calcular hwebsci:0

Onde:
- ano inicial e ano final são os anos do período para o qual o relatório será gerado e/ou o algoritmo de credenciamento do PPGEE será executado (ver também as configurações em `config_ppgee.txt`); 
- qualis é o arquivo que será usado para a classificação Qualis dos artigos publicados (os arquivos de classificação estão na pasta jcr_qualis). Uma observação é que para as Engenharias IV o arquivo a ser usado atualmente é o qualis_todasareas_periodicos_2020.csv;
- pg é o nome do programa de pós graduação em análise;
- apagar_csv_producao indica, caso igual a 1, que os arquivos .csv gerados durante a execução do programa devem ser apagados ao final da execução (tenho sempre mantido ele igual a 0 (zero));
- calcular indcapes indica, caso igual a 1, que os indicadores da capes devem ser calculados. Na realidade, esses indicadores ainda estão em fase de testes, não são calculados pelo lucylattes;
- calcular hwebsci indica, caso igual a 1, que o "índice h" deve ser calculado.

2. As configurações para o PPGEE-Lucy estão no arquivo `config_ppgee.txt`. Assim como no caso anterior, as linhas do arquivo devem ser mantidas na ordem em que se encontram e são as seguintes:

- run_html_report: 1
- run_authors_classification: 0
- authors_classification_year: 2026
- run_credenciamento: 1
- run_confere_dados: 0
- run_bolsas: 0

Onde:
- run_html_report indica, caso igual a 1, que o relatório html original do script lucylattes deve ser gerado;
- run_authors_classification indica, caso igual a 1, que a classificação dos autores de artigos (se docentes, discentes, pós-docs ou egressos) deve ser gerada;
- authors_classification_year é o ano que deve ser usado para a classificação dos autores de artigos e cálculo de bolsas (delta PAD). Isto é necessário porque a classificação dos autores depende do ano (um discente neste ano pode se transformar em um egresso no ano seguinte, por exemplo).
- run_credenciamento indica, caso igual a 1, que o algoritmo de credenciamento de docentes do PPGEE (conforme a **Resolução 01/2026**) deve ser executado. Nesse caso, a faixa de anos utilizada para o credenciamento será buscada no arquivo `config_tk.txt` (`ano inicial` e `ano final`). Segundo o Art. 6° da Resolução 01/2026, o credenciamento é realizado anualmente no início de cada ano considerando os quatro anos calendário anteriores (`ano-4` até `ano-1`). Por exemplo, para a avaliação no início de 2027, utiliza-se `ano inicial:2023` e `ano final:2026`.
- run_confere_dados indica, caso igual a 1, que o processo de credenciamento não será executado normalmente (isto é, com as informações extraídas dos arquivos Lattes), mas a partir de um arquivo com a produção do período que sofreu verificação manual pelos docentes, para identificar e corrigir inconsistências na obtenção dos dados.
- run_bolsas indica, caso igual a 1, que o algoritmo de pontuação dos docentes para efeito de alocação de bolsas (cálculo dos delta PAD), será executado.

## Credenciamento Docente (Resolução 01/2026)

O módulo `ppgee_resources/credenciamentoppgee.py` implementa os critérios da **Resolução 01/2026 do PPGEE-UFMG** (disponível em `ppgee_data/Resolucao_01_2026_credenciamento_assinado.pdf`), que substitui a Resolução 04/2024:

- **Artigos em periódicos (Art. 2°, item 1)**: são contabilizados apenas os artigos publicados na faixa de 4 anos calendário configurada em periódicos com **fator de impacto JCR (Journal Citation Reports) mais recente igual ou superior a 1,5**. A classificação Qualis não é mais utilizada no credenciamento.
- **Patentes concedidas (Art. 2°, item 2)**: são contabilizadas todas as patentes concedidas nos 4 anos calendário da janela de avaliação.
- **Índice `pd` (Art. 3°)**: para cada docente candidato, sendo $n$ a soma do número de artigos elegíveis (JCR ≥ 1,5) e patentes concedidas, e $nd_i$ o número de autores da $i$-ésima produção que pertencem à lista atual de docentes candidatos, calcula-se:

$$pd = \sum_{i=1}^{n} \frac{1}{nd_i}$$

  O cálculo é feito com aritmética racional exata (`fractions.Fraction`) para evitar erros de arredondamento em ponto flutuante na fronteira do limiar (por exemplo, $6 \times \frac{1}{3} = 2{,}0$).
- **Limiar e processo iterativo (Art. 4° e Art. 5°)**: a lista de candidatos é ordenada de forma decrescente por `pd`; enquanto o menor `pd` for inferior ao limiar **2,0**, os docentes com o menor valor `pd` são removidos da lista e os índices `pd` dos remanescentes são recalculados (pois $nd_i$ pode diminuir).
- **Compatibilidade com regras anteriores**: o script antigo de credenciamento (Resolução 04/2024, baseado em Qualis A1–A4 + JCR ≥ 1,5 e indicador `PPQ`) foi preservado em `ppgee_resources/credenciamentoppgee_old.py`.

## Como obter os arquivos de JCR atualizados (Portal de Periódicos da CAPES)

Como o JCR (Journal Impact Factor — JIF) é uma base proprietária da Clarivate, os dados atualizados devem ser exportados manualmente pelo **Portal de Periódicos da CAPES** e salvos em `jcr_qualis/jcr_2025/`:

1. Acesse o [Portal de Periódicos da CAPES](https://www.periodicos.capes.gov.br/) e faça login pelo **Acesso CAFe** selecionando a **UFMG**.
2. No menu principal, vá em **Acervo → Lista de bases** (ou filtre a busca por **Bases**) e pesquise por **Journal Citation Reports** (`JCR`).
3. Acesse a base **Journal Citation Reports (Clarivate)**.
4. Clique em **Browse Journals** (ou **Browse Categories**) e utilize o painel lateral **Filter**:
   - Em **JCR Year**, selecione o ano mais recente disponível (ex.: `2025`).
   - Em **Category**, selecione as categorias de interesse do PPGEE (ex.: *Engineering, Electrical & Electronic*, *Automation & Control Systems*, *Telecommunications*, *Computer Science, Artificial Intelligence*, *Energy & Fuels*, *Multidisciplinary Sciences*, etc.) e clique em **Apply**.
5. No canto superior direito da tabela, clique em **Export** e selecione **CSV**.
6. Salve todos os arquivos CSV exportados dentro da pasta `jcr_qualis/jcr_2025/`.

> **Atenção ao limite de 600 registros por arquivo:** a interface web do JCR da Clarivate limita cada exportação a **no máximo 600 periódicos por arquivo CSV**, não permitindo baixar a base inteira de uma só vez. Se a combinação de categorias selecionadas ultrapassar 600 periódicos, a exportação será truncada (cortando os periódicos de menor JIF). Por isso, divida as exportações em vários CSVs menores (por grupos de categorias) e salve todos em `jcr_qualis/jcr_2025/`.

A função `carrega_tabela_jcr()` (e sua variante `carrega_tabela_jcr_com_metadados()`) de `ppgee_resources/credenciamentoppgee.py` lê automaticamente **todos os arquivos `.csv`/`.xlsx` dentro de `jcr_qualis/jcr_2025/`**, consolida os valores por `ISSN` e `eISSN` (com normalização de 8 dígitos), preserva o pareamento entre ISSN impresso/eletrônico e nome oficial do periódico, e trata automaticamente as linhas de metadados no topo, a vírgula extra no fim das linhas e o rodapé de copyright da Clarivate.

Caso existam periódicos com JCR ativo pertencentes a categorias não exportadas do portal da Clarivate, eles podem ser incluídos em um CSV complementar dentro da mesma pasta — como `jcr_qualis/jcr_2025/jcr_complementar_auditoria.csv` (colunas `Journal name,ISSN,eISSN,Category,Edition,2025 JIF,Observacao`) — que será carregado automaticamente em conjunto com as exportações oficiais.

Para conferir rapidamente quais categorias já estão cobertas pelos CSVs baixados, você também pode executar isoladamente o utilitário:

```bash
python3 ppgee_resources/lista_categorias_jcr.py
```

## Arquivos de dados:

> **Importante:** todos os arquivos `.csv` em `ppgee_data/` possuem uma primeira linha de cabeçalhos cujos nomes devem ser respeitados exatamente. Além disso, o arquivo legado `jcr_qualis/jcr_factor.csv` **não é mais utilizado** em nenhuma etapa do procedimento — todas as análises utilizam exclusivamente os CSVs coletados em `jcr_qualis/jcr_2025/`.

### 1. Credenciamento Docente (Resolução 01/2026)
- **`xml_zip/*.zip`**: currículos Lattes dos docentes candidatos (extraídos automaticamente para `csv_producao/fullname_all.csv`, `csv_producao/papers_all.csv` e `csv_producao/patents_all.csv`).
- **`jcr_qualis/jcr_2025/`**: diretório contendo todos os arquivos CSV exportados do Clarivate JCR (e eventuais complementos de auditoria, como `jcr_complementar_auditoria.csv`). É a **única fonte de JCR** utilizada no credenciamento (a classificação Qualis não é utilizada nesta análise).
- **`ppgee_data/Docentes-PPGEE-NomesAlternativos.csv`**: nomes alternativos para docentes do PPGEE (ex.: sobrenomes com `FILHO`, `JUNIOR`, etc.), usados para identificar coautorias entre docentes candidatos. Cabeçalho: `"NAME"`.
- **`ppgee_data/periodicos_sem_jcr_comentarios.csv`**: base persistente de comentários/justificativas e vínculos de ISSN para periódicos sem JCR (`ISSN`, `ISSN_L`, `JOURNAL`, `COMENTARIO`, `ORIGEM`). Entradas já cadastradas (`ORIGEM = Manual` ou `Auditoria`) são preservadas entre execuções; para ISSNs novos ainda não cadastrados, o `credenciamentoppgee.py` consulta automaticamente a API pública **OpenAlex** (`api.openalex.org`) para obter país, editora, tipo de publicação e o `ISSN_L` (*linking ISSN*, usado para unificar ISSN impresso e eletrônico), gerando um comentário curto e atualizando automaticamente este arquivo CSV. Em caso de falha temporária de rede, o CSV não é poluído e a consulta é refeita na próxima execução.
- **`ppgee_data/Resolucao_01_2026_credenciamento_assinado.pdf`**: cópia da Resolução 01/2026 do PPGEE-UFMG que define os critérios vigentes de credenciamento docente (documento normativo de referência).
- **Configurações utilizadas**: `ano inicial` e `ano final` em `config_tk.txt`; `run_credenciamento` em `config_ppgee.txt`.

### 2. Classificação de Autores (Relatório Sucupira)
- **`xml_zip/*.zip`**: currículos Lattes (extraídos para `csv_producao/fullname_all.csv`, `csv_producao/papers_uniq.csv` e `csv_producao/worksevents_uniq.csv`).
- **`ppgee_data/Docentes-PPGEE-NomesAlternativos.csv`**: nomes alternativos para docentes do PPGEE. Cabeçalho: `"NAME"`.
- **`ppgee_data/Discentes-PPGEE-ano.csv`**: discentes do PPGEE no ano específico (ex.: `Discentes-PPGEE-2024.csv`). Cabeçalhos: `"FULL_NAME"`, `"NIVEL"` (M/D), `"MATRICULA"` e `"ORIENTADOR"`. Caso um discente tenha mais de uma forma de nome nas publicações, inclua todas as variações.
- **`ppgee_data/Egressos-PPGEE-ano.csv`**: egressos do PPGEE (ano específico e pelo menos os cinco anos anteriores). Cabeçalhos: `"FULL_NAME"`, `"NIVEL"`, `"ORIENTADOR"` e `"DEFESA"` (`dd/mm/yy`).
- **`ppgee_data/Posdoc-PPGEE-ano.csv`**: pós-docs do PPGEE no ano específico. Cabeçalhos: `"FULL_NAME"`, `"NIVEL"` (P), `"MATRICULA"`, `"ORIENTADOR"` e `"DEFESA"`.
- **Configurações utilizadas**: `run_authors_classification` e `authors_classification_year` em `config_ppgee.txt`.

### 3. Alocação de Bolsas (Delta PAD)
- **`xml_zip/*.zip`**: currículos Lattes (extraídos para `csv_producao/fullname_all.csv`, `csv_producao/papers_all.csv`, `csv_producao/patents_all.csv` e `csv_producao/books_all.csv`).
- **`jcr_qualis/jcr_2025/`**: base JCR aplicada aos artigos durante a extração (`resources/paper_jcr.py`).
- **`jcr_qualis/<arquivo_qualis>.csv`**: tabela Qualis definida em `config_tk.txt` (ex.: `qualis_todasareas_periodicos_2020.csv`).
- **`ppgee_data/Docentes-PPGEE-NomesAlternativos.csv`**: nomes alternativos para docentes do PPGEE. Cabeçalho: `"NAME"`.
- **`ppgee_data/Defesas-PPGEE-ano.csv`**: defesas ocorridas no ano específico (ex.: `Defesas-PPGEE-2024.csv`). Cabeçalhos: `"FULL_NAME"`, `"NIVEL"` (D, P ou M), `"MATRICULA"`, `"DEFESA"`, `"ORIENTADOR"`, `"COORIENTADOR 1"`, `"COORIENTADOR 2"`, `"COORIENTADOR 3"` (`FALSO` se inexistente) e `"TEXTO FINAL"` (`S` ou `N`).
- **Configurações utilizadas**: `run_bolsas` e `authors_classification_year` em `config_ppgee.txt`; `qualis` em `config_tk.txt`.

### 4. Extração Base e Relatório HTML (`lucyLattes` original)
- **`xml_zip/*.zip`**: currículos Lattes em formato `.zip` (nome de 16 dígitos + `.zip`, contendo `curriculo.xml`).
- **`jcr_qualis/jcr_2025/`**: base JCR usada por `resources/paper_jcr.py` durante a extração dos artigos.
- **`jcr_qualis/<arquivo_qualis>.csv`**: tabela Qualis configurada em `config_tk.txt` (ex.: `qualis_todasareas_periodicos_2020.csv`).
- **Configurações utilizadas**: `config_tk.txt` (`ano inicial`, `ano final`, `qualis`, `pg`, `apagar csv_producao`, `calcular indcapes`, `calcular hwebsci`) e `run_html_report` em `config_ppgee.txt`.

## Arquivos de saída:

### 1. Credenciamento Docente (`ppgee_out/credenciamento/`)
Resultados do algoritmo iterativo de credenciamento docente (Resolução 01/2026):
- `docentes0.xlsx` até `docentesi.xlsx`: docentes candidatos em cada iteração, ordenados de forma decrescente pelo índice **`PD`** (com detalhamento em `PD`, `PD_ARTIGOS` e `PD_PATENTES`). Na última iteração, todos os docentes remanescentes possuem `PD >= 2`.
- `docentes_colaboradores.xlsx`: listagem dos docentes que não atingiram o limiar `PD >= 2`, ordenados do maior para o menor `PD`, podendo ser utilizada para definição dos docentes colaboradores.
- `artigos0.xlsx` até `artigosi.xlsx`: artigos dos docentes candidatos na faixa de anos, contendo `FULL_NAME`, `TITLE`, `YEAR`, `DOI`, `JOURNAL`, `ISSN`, `JCR` (atualizado a partir de `jcr_qualis/jcr_2025/`), `CONTABILIZADO` (`True`/`False` indicando `JCR >= 1,5`), `NUM_DOCENTES` ($nd_i$) e `AUTHOR`.
- `patentes0.xlsx` até `patentesi.xlsx`: patentes concedidas no período, com país, datas de depósito e concessão, número de docentes candidatos autores ($nd_i$) e lista de autores.
- `periodicos_sem_jcr.xlsx`: listagem consolidada de todos os periódicos que receberam publicações no período mas **não possuem JCR válido** nos CSVs de `jcr_qualis/jcr_2025/` (`ISSN`, `JOURNAL`, `SITUACAO_JCR`, `PUBS_DOCENTES`, `ARTIGOS_UNICOS` e `COMENTARIOS`). Periódicos cadastrados no Lattes ora pelo ISSN impresso, ora pelo eletrônico são **unificados automaticamente** via `ISSN_L` (exibindo ambos os ISSNs no formato `ISSN1 / ISSN2`), e `ARTIGOS_UNICOS` é calculado sobre títulos normalizados. A coluna `COMENTARIOS` é preenchida a partir de `ppgee_data/periodicos_sem_jcr_comentarios.csv` e enriquecida via OpenAlex para periódicos novos.
- `periodicos_jcr_inferior.xlsx`: listagem consolidada dos periódicos com publicações no período que possuem JCR cadastrado, porém **inferior a 1,5** (`ISSN`, `JOURNAL`, `JCR`, `PUBS_DOCENTES` e `ARTIGOS_UNICOS`). Entradas duplicadas por variações de grafia no Lattes ou por uso distinto de ISSN impresso e eletrônico são **unificadas automaticamente** com base nos metadados do JCR (exibindo `ISSN1 / ISSN2` e o nome oficial do periódico), com `ARTIGOS_UNICOS` deduplicado por título normalizado.
- `categorias_jcr.xlsx`: registro das categorias WoS/JCR efetivamente exportadas por completo da Clarivate (arquivos com cabeçalho `Selected Categories:`; arquivos complementares avulsos como `jcr_complementar_auditoria.csv` são excluídos desta listagem para evitar falsa impressão de cobertura total da categoria), dividido em duas abas: `Categorias_Consolidadas` (`CATEGORIA`, `QTD_ARQUIVOS`, `ARQUIVOS`) e `Por_Arquivo` (`ARQUIVO`, `ORIGEM`, `CATEGORIA`).

### 2. Classificação de Autores (`ppgee_out/classificaautores/`)
- `artigosclassificados-PPGEE-ano.xlsx`: artigos publicados no ano selecionado com a classificação dos autores (docentes, discentes, egressos ou pós-docs).
- `eventosclassificados-PPGEE-ano.xlsx`: trabalhos em eventos publicados no ano selecionado com a classificação dos autores.

### 3. Alocação de Bolsas (`ppgee_out/pad_bolsas/`)
- `PAD_docentesano.xlsx`: pontuação delta PAD por docente para alocação de bolsas (defesas, artigos, patentes, livros e total).
- `artigosano.xlsx`, `livrosano.xlsx` e `patentesano.xlsx`: planilhas de apoio com a produção considerada no cálculo do delta PAD.

### 4. Extração Base e Relatório HTML (`csv_producao/` e `relatorio/`)
- **`csv_producao/`**: arquivos CSV intermediários com toda a produção extraída dos currículos Lattes (consumidos pelas análises acima).
- **`relatorio/`**: síntese da produção gerada pelo `lucyLattes` original (`relatorio_producao.html`, `csv_report/`, `figures/` e `report_setup.json`).

## Observações:

- No PPGEE-Lucy ainda há a possibilidade de rodar o `lucylattes` original. Basta executar, com o `python3`, o aplicativo `app_lucyLattes.py` ao invés do `app_ppgeelucy.py`. Maiores detalhes na documentação original do `lucylattes`: https://github.com/rafatieppo/lucylattes ;
- Os arquivos do PPGEE-Lucy estão bem separados dos arquivos do `lucylattes` original: código de funções em `ppgee_resources/` (os do `lucylattes` estão em `resources/`) e arquivos de dados e saída em `ppgee_data/` e `ppgee_out/`. Os arquivos `app_ppgeelucy.py` e `ppgeelucy.py` não interferem nos originais (`app_lucyLattes.py`, `lucyLattes.py`).
- O script anterior de credenciamento (Resolução 04/2024) está mantido em `ppgee_resources/credenciamentoppgee_old.py` para compatibilidade histórica.

## A fazer:

- Incluir a identificação de autores que sejam alunos de graduação. Isso não parece complicado, basta usar a mesma lógica de identificação de discentes ou de egressos. No caso do PPGEE-UFMG a maior dificuldade parece estar na obtenção dos dados dos alunos da graduação;
- Gerar os indicadores utilizados pela Comissão de Área das Engenharias IV;
- Incluir ferramentas para a detecção de anomalias nos dados do PPGEE-UFMG.

## Autores:
- Renato Cardoso Mesquita (PPGEE-Lucy), rencmbr@gmail.com, https://github.com/rencmbr

Baseado nos trabalhos de:
- Rafael Tieppo (autor do `lucylattes`), rafaeltieppo@yahoo.com.br , https://rafatieppo.github.io/
- Ricardo Hiroshi Caldeira Takahashi (classificação de autores) 
- Alessandro Beda (rotinas em Matlab para credenciamento docente)

## xml schemas


- general data

```
<CURRICULO-VITAE
    <DADOS-GERAIS
        <RESUMO-CV
        <ENDERECO
            <ENDERECO-PROFISSIONAL
        </ENDERECO>
    </DADOS-GERAIS>
```


- ppe
```
<CURRICULO-VITAE
    <ATUACOES-PROFISSIONAIS>
        <ATUACAO-PROFISSIONAL
            <ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
                <PARTICIPACAO-EM-PROJETO
                    <PROJETO-DE-PESQUISA
                        <EQUIPE-DO-PROJETO>
                        </EQUIPE-DO-PROJETO>
                    </PROJETO-DE-PESQUISA>
                </PARTICIPACAO-EM-PROJETO>
            </ATIVIDADES-DE-PARTICIPACAO-EM-PROJETO>
        </ATUACAO-PROFISSIONAL>
    </ATUACOES-PROFISSIONAIS>
```

- books

```
<CURRICULO-VITAE
    <PRODUCAO-BIBLIOGRAFICA>
        <LIVROS-E-CAPITULOS>
            <LIVROS-PUBLICADOS-OU-ORGANIZADOS>
                <LIVRO-PUBLICADO-OU-ORGANIZADO>
                    <DADOS-BASICOS-DO-LIVRO />
                    <AUTORES />
                </LIVRO-PUBLICADO-OU-ORGANIZADO
            </LIVROS-PUBLICADOS-OU-ORGANIZADOS>
        </LIVROS-E-CAPITULOS
    </PRODUCAO-BIBLIOGRAFICA>
```

- chapters

```
<CURRICULO-VITAE
    <PRODUCAO-BIBLIOGRAFICA>
        <LIVROS-E-CAPITULOS>
            <CAPITULOS-DE-LIVROS-PUBLICADOS>
                <CAPITULO-DE-LIVRO-PUBLICADO>
                    <DADOS-BASICOS-DO-CAPITULO />
                    <AUTORES />
                </CAPITULO-DE-LIVRO-PUBLICADO
            </CAPITULOS-DE-LIVROS-PUBLICADOS>
        </LIVROS-E-CAPITULOS
    </PRODUCAO-BIBLIOGRAFICA>
```

- advising finished

```
<CURRICULO-VITAE
    <OUTRA-PRODUCAO>
        <ORIENTACOES-CONCLUIDAS>
            <ORIENTACOES-CONCLUIDAS-PARA-MESTRADO
            </ORIENTACOES-CONCLUIDAS-PARA-MESTRADO>
            <ORIENTACOES-CONCLUIDAS-PARA-DOUTORADO
            </ORIENTACOES-CONCLUIDAS-PARA-DOUTORADO>
            <ORIENTACOES-CONCLUIDAS-PARA-POS-DOUTORADO
            </ORIENTACOES-CONCLUIDAS-PARA-POS-DOUTORADO>
            <OUTRAS-ORIENTACOES-CONCLUIDAS
            </OUTRAS-ORIENTACOES-CONCLUIDAS>
        </ORIENTACOES-CONCLUIDAS
    </OUTRA-PRODUCAO>
```

- advising running

```
<CURRICULO-VITAE
    <DADOS-COMPLEMENTARES>
        <ORIENTACOES-EM-ANDAMENTO>
            <ORIENTACAO-EM-ANDAMENTO-DE-MESTRADO>
            </ORIENTACAO-EM-ANDAMENTO-DE-MESTRADO>
            <ORIENTACAO-EM-ANDAMENTO-DE-DOUTORADO>
            </ORIENTACAO-EM-ANDAMENTO-DE-DOUTORADO>
            <ORIENTACAO-EM-ANDAMENTO-DE-POS-DOUTORADO>
            </ORIENTACAO-EM-ANDAMENTO-DE-POS-DOUTORADO>
            <ORIENTACAO-EM-ANDAMENTO-DE-INICIACAO-CIENTIFICA>
            </ORIENTACAO-EM-ANDAMENTO-DE-INICIACAO-CIENTIFICA>
            <OUTRAS-ORIENTACOES-EM-ANDAMENTO>
            </OUTRAS-ORIENTACOES-EM-ANDAMENTO>
        </ORIENTACOES-EM-ANDAMENTO
    </DADOS-COMPLEMENTARES>
</CURRICULUM-VITAE>

```

- teaching

```
<CURRICULO-VITAE
    <ATUACOES-PROFISSIONAIS>
        <ATUACAO-PROFISSIONAL
            <ATIVIDADES-DE-ENSINO>
                <ENSINO
                    <DISCIPLINA
                    </DISCIPLINA>
                </ENSINO
            </ATIVIDADES-DE-ENSINO>
        </ATUACAO-PROFISSIONAL>
    </ATUACOES-PROFISSIONAIS>
```

- courses

```
<CURRICULO-VITAE
    <PRODUCAO-TECNICA>
        <DEMAIS-TIPOS-DE-PRODUCAO-TECNICA>
            <CURSO-DE-CURTA-DURACAO-MINISTRADO
            </CURSO-DE-CURTA-DURACAO-MINISTRADO>
        </DEMAIS-TIPOS-DE-PRODUCAO-TECNICA>
    </PRODUCAO-TECNICA>
```

- papers

```
<CURRICULO-VITAE
    <PRODUCAO-BIBLIOGRAFICA>
        <ARTIGOS-PUBLICADOS
            <ARTIGO-PUBLICADO>
                <DADOS-BASICOS-DO-ARTIGO />
                <AUTORES />
            </ARTIGO-PUBLICADO>
        </ARTIGOS-PUBLICADOS>
    </PRODUCAO-BIBLIOGRAFICA>
```

- worksevents

```
<CURRICULO-VITAE
    <PRODUCAO-BIBLIOGRAFICA>
        <TRABALHOS-EM-EVENTOS>
            <TRABALHO-EM-EVENTOS>
                <DADOS-BASICOS-DO-EVENTO />
            </TRABALHO-EM-EVENTOS>
                <AUTORES />
        </TRABALHOS-EM-EVENTOS>
    </PRODUCAO-BIBLIOGRAFICA>
```

- patentes

```
<CURRICULO-VITAE
    <PRODUCAO-TECNICA>
        <PATENTE>
            <DADOS-BASICOS-DA-PATENTE />
            <DETALHAMENTO-DA-PATENTE>
                <REGISTRO-OU-PATENTE />
             </DETALHAMENTO-DA-PATENTE>    
            <AUTORES />
        </PATENTE>
    </PRODUCAO-TECNICACA>
    ```

