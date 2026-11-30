# Investimentos em Educação em Tempo Integral

Painel interativo (Streamlit) com as propostas do Ministério da Educação no Transferegov ligadas à
educação em tempo integral: construção de escolas e creches do Novo PAC e ações de formação.

**O que o painel mostra**

- Indicadores: valor global, repasse do MEC, propostas, propostas com contrato de obra, municípios e salas de aula previstas
- Mapa por UF (propostas, valor, contratos e % com contrato), com destaques e filtro por clique
- Evolução anual de pactuações e contratos de obra, no ano e acumulado
- Distribuição por região, modelo de projeto, eixo, esfera e tipo de intervenção
- Os 10 maiores municípios proponentes
- Tabela pesquisável com link para a ficha de cada proposta e download em CSV

## Estrutura

```
app.py                          # o painel
dados.py                        # leitura, filtros, agregações e formatação
dados/propostas_tempo_integral.csv   # uma linha por proposta (gerado a partir da planilha)
scripts/preparar_dados.py       # gera o CSV a partir da planilha do Transferegov
requirements.txt
.streamlit/config.toml          # tema (verde)
```

## Rodar no computador

```bash
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Publicar no Streamlit Community Cloud

1. Crie um repositório no GitHub e envie todos os arquivos desta pasta (inclusive `dados/` e `.streamlit/`).
2. Acesse https://share.streamlit.io, entre com sua conta do GitHub e clique em **Create app**.
3. Escolha o repositório, a branch `main` e o arquivo principal `app.py`.
4. Clique em **Deploy**. O endereço fica no formato `https://<nome>.streamlit.app`.

Cada `git push` no repositório atualiza o app automaticamente.

## Atualizar os dados

Baixe a planilha nova do Transferegov e rode:

```bash
python scripts/preparar_dados.py planilha.xlsx dados/propostas_tempo_integral.csv
```

Depois faça commit e push do CSV atualizado.

## Metodologia

- Cada proposta é contada uma vez (a planilha original repete a proposta em uma linha por contrato).
- Entram os programas “Escolas em Tempo Integral” do Novo PAC, creches cujo objeto declara tempo integral e
  ações de formação que mencionam educação ou tempo integral.
- A planilha não tem datas: o ano da pactuação vem do número da proposta e o ano do contrato, do número do contrato.
- A UF é extraída do texto do objeto ou deduzida pelo município (a planilha não tem coluna de UF).
- Modelo de projeto, tipo de intervenção e salas de aula são lidos do texto do objeto.
- Valores são os pactuados (repasse + contrapartida), não os pagos.

Fonte: Transferegov.br — dados abertos (licença ODbL).
