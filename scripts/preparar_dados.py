"""Gera dados/propostas_tempo_integral.csv a partir da planilha do Transferegov.

Uso:  python scripts/preparar_dados.py planilha.xlsx dados/propostas_tempo_integral.csv
"""
import pandas as pd,re,json,unicodedata,sys
df=pd.read_excel(sys.argv[1]) if sys.argv[1].lower().endswith(('.xlsx','.xls')) else pd.read_pickle(sys.argv[1])
for c in ['Código Programa','Nº Proposta','Nome Programa','Objeto','Município','Objeto Contrato','Nº Contrato']: df[c]=df[c].astype(str)
p=df.drop_duplicates('Nº Proposta').copy()
U=lambda s:s.fillna('').str.upper()
m=U(p['Nome Programa']).str.contains('TEMPO INTEGRAL')|U(p['Objeto']).str.contains('TEMPO INTEGRAL|EDUCAÇÃO INTEGRAL|EDUCACAO INTEGRAL')
q=p[m].copy()
def eixo(r):
    n=r['Nome Programa'].upper()
    if 'TEMPO INTEGRAL' in n: return 'Escolas em Tempo Integral'
    if 'CRECHE' in n: return 'Creches em Tempo Integral'
    return 'Formação e Projetos'
q['eixo']=q.apply(eixo,axis=1)
def strip(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn').upper()
def tipo(r):
    o=strip(r['Objeto'])
    if r['eixo']=='Formação e Projetos': return 'Formação / projeto'
    if re.search(r'\bAMPLIA',o): return 'Ampliação'
    if re.search(r'\bREFORMA|REQUALIFICA|ADEQUA',o): return 'Reforma / requalificação'
    if re.search(r'CONCLUS|RETOMADA',o): return 'Conclusão de obra'
    if re.search(r'AQUISI|EQUIPA|MOBILI',o): return 'Equipamentos / estruturação'
    return 'Construção'
q['tipo']=q.apply(tipo,axis=1)
def modelo(r):
    o=strip(r['Objeto'])
    if r['eixo']=='Creches em Tempo Integral':
        if re.search(r'TIPO\s*(1|I)\b',o): return 'Creche Tipo 1'
        if re.search(r'TIPO\s*(2|II)\b',o): return 'Creche Tipo 2'
        return 'Creche (outro)'
    if r['eixo']=='Formação e Projetos': return 'Não se aplica'
    mm=re.search(r'\b0?(5|9|13)\s*SALAS',o)
    if mm: return f'Escola {mm.group(1)} salas'
    if 'PROJETO PROPRIO' in o: return 'Projeto próprio'
    return 'Não informado'
q['modelo']=q.apply(modelo,axis=1)
UFS='AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split()
NOMES={'ACRE':'AC','ALAGOAS':'AL','AMAPA':'AP','AMAZONAS':'AM','BAHIA':'BA','CEARA':'CE','DISTRITO FEDERAL':'DF','ESPIRITO SANTO':'ES','GOIAS':'GO','MARANHAO':'MA','MATO GROSSO DO SUL':'MS','MATO GROSSO':'MT','MINAS GERAIS':'MG','PARAIBA':'PB','PARANA':'PR','PERNAMBUCO':'PE','PIAUI':'PI','RIO DE JANEIRO':'RJ','RIO GRANDE DO NORTE':'RN','RIO GRANDE DO SUL':'RS','RONDONIA':'RO','RORAIMA':'RR','SANTA CATARINA':'SC','SAO PAULO':'SP','SERGIPE':'SE','TOCANTINS':'TO','PARA':'PA'}
rx=re.compile(r'[/\-–(]\s*(' + '|'.join(UFS)+r')\b')
def uf_txt(s):
    s=strip(s)
    f=rx.findall(s)
    if f: return f[-1]
    for k,v in NOMES.items():
        if re.search(r'\b(ESTADO D[EOA]S? |, |/ ?|- ?)'+k+r'\b',s): return v
    for k,v in NOMES.items():
        if k=='PARA': continue
        if re.search(r'\b'+k+r'\b',s): return v
    return None
def uf_txt2(o):
    if re.search(r'\b(Par[áÁ]|PAR[ÁÁ])\b(?!\s+[dD][eE]\s+[mM][iI][nN][aA][sS])',str(o)): return 'PA'
    f=re.findall(r'\s(' + '|'.join(UFS)+r')(?=[\s.,;)]|$)',str(o))
    if f: return f[-1]
    f=re.findall(r'\s(Ba|Pe|Ce|Mg|Sp)(?=[\s.,;)]|$)',str(o))
    return f[-1].upper() if f else None
MAN={'PORCIÚNCULA':'RJ','SERRANA':'SP','PRADÓPOLIS':'SP','VILA VELHA':'ES','BOM JESUS DA LAPA':'BA','RIACHO DOS CAVALOS':'PB','SÃO DESIDÉRIO':'BA','SÃO BERNARDO DO CAMPO':'SP','DIVINÓPOLIS DO TOCANTINS':'TO','CASTILHO':'SP','PAÇO DO LUMIAR':'MA','HORTOLÂNDIA':'SP','TUPÃ':'SP','CONCEIÇÃO DO ARAGUAIA':'PA','CAMPOS LINDOS':'TO','ÁGUA AZUL DO NORTE':'PA','MIRACEMA DO TOCANTINS':'TO'}
q['uf0']=q['Objeto'].map(uf_txt2)
q['uf']=q['Objeto'].map(uf_txt)
# learn município->UF from all proposals text
p['uf_t']=p['Objeto'].map(uf_txt)
mp=p.dropna(subset=['uf_t']).groupby('Município')['uf_t'].agg(lambda s:s.value_counts().index[0])
cnt=p.dropna(subset=['uf_t']).groupby('Município')['uf_t'].nunique()
q['uf']=q['uf'].fillna(q['uf0']).fillna(q['Município'].map(MAN)).fillna(q['Município'].map(mp))
q.loc[q['Objeto'].str.contains('REDE SUL'),'uf']='RS'
q['ano']=q['Código Programa'].str[5:9]
print(q['eixo'].value_counts(),q['tipo'].value_counts(),q['modelo'].value_counts(),q['uf'].isna().sum(),q['ano'].value_counts(),sep='\n',file=sys.stderr)
print(q[q.uf.isna()][['Município','Objeto']].to_string(),file=sys.stderr);print(q.uf.value_counts().to_dict(),file=sys.stderr)
def ano_c(c):
    c=str(c).strip()
    if c in ('-',''): return None
    m=re.search(r'(?<!\d)(202[3-7])(?!\d)',c)
    if m: return m.group(1)
    m=re.match(r'^(202[3-7])[01]\d',c)
    if m: return m.group(1)
    m=re.search(r'/\s*(2[3-7])(?!\d)',c)
    if m: return '20'+m.group(1)
    return None
cont=df[df['Nº Proposta'].isin(q['Nº Proposta'])].copy()
cont['tem']=cont['Nº Contrato'].astype(str).str.strip().ne('-')
cont['anoc']=cont['Nº Contrato'].map(ano_c)
tem=cont.groupby('Nº Proposta')['tem'].any()
anoc=cont.dropna(subset=['anoc']).groupby('Nº Proposta')['anoc'].min()
SALAS={'Escola 5 salas':5,'Escola 9 salas':9,'Escola 13 salas':13}
rows=[]
for _,r in q.iterrows():
    rows.append(dict(proposta=r['Nº Proposta'],instrumento=str(r['Nº Instrumento']),programa=r['Nome Programa'],eixo=r['eixo'],tipo=r['tipo'],modelo=r['modelo'],
      municipio=r['Município'].title(),uf=(r['uf'] if isinstance(r['uf'],str) else 'N/I'),esfera={'Administração Pública Municipal':'Municipal','Administração Pública Estadual ou do Distrito Federal':'Estadual/DF','Organização da Sociedade Civil':'OSC'}[r['Natureza Jurídica']],
      modalidade=r['Modalidade'].title(),ano=r['ano'],valor_global=round(float(r['Valor Global']),2),valor_repasse=round(float(r['Valor de Repasse']),2),
      com_contrato=bool(tem.get(r['Nº Proposta'],False)),
      ano_contrato=(anoc.get(r['Nº Proposta']) if tem.get(r['Nº Proposta'],False) and r['Nº Proposta'] in anoc.index else ('Sem data' if tem.get(r['Nº Proposta'],False) else 'Sem contrato')),
      salas=SALAS.get(r['modelo'],0),
      objeto=re.sub(r'\s+',' ',r['Objeto']).strip()[:280],link=r['Link Externo']))
REG={'N':'AC AM AP PA RO RR TO','NE':'AL BA CE MA PB PE PI RN SE','CO':'DF GO MS MT','SE':'ES MG RJ SP','S':'PR RS SC'}
NOMEREG={'N':'Norte','NE':'Nordeste','CO':'Centro-Oeste','SE':'Sudeste','S':'Sul'}
u2r={u:NOMEREG[k] for k,v in REG.items() for u in v.split()}
for x in rows:
    x['regiao']=u2r.get(x['uf'],'N/I'); x['contrapartida']=round(x['valor_global']-x['valor_repasse'],2)
out=pd.DataFrame(rows)
out.to_csv(sys.argv[2],index=False,encoding='utf-8')
print(len(out),'propostas gravadas em',sys.argv[2],file=sys.stderr)
