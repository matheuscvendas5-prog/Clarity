import json,re
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter as L
L_='/tmp/claude-0/s/048360681891/scratchpad/lev/am.json'
S={s['grupo'][0]+str(s['ordem']):s for s in json.load(open(L_))}
NC='não confirmado'; IF='https://www.ifood.com.br/delivery/sao-jose-dos-campos-sp/'
# ig, ifood, 99, whatsapp, cardápio/sistema, links, classe, observação
D={
'l2':(NC,NC,NC,'Sim: o link do perfil no Google abre o WhatsApp',NC,[],'A','O link aponta para (12) 98861-7849, diferente do telefone do perfil'),
'l3':('@saints.grill',NC,NC,'Sim: link no Linktree','Sim: Instadelivery',['https://instadelivery.com.br/saintsgrill','https://linktr.ee/Saints.grill'],'B',''),
'l4':('@saddamburguer','Sim',NC,NC,'Sim: Saipos',['https://saddamburguer.saipos.com/',IF+'saddam-burguer-residencial-de-ville/8273e864-dff4-44b3-8073-cc9785798515','https://www.instagram.com/saddamburguer/'],'B',''),
'l5':(NC,'Sim',NC,NC,NC,[IF+'faceburger-bosque-dos-eucaliptos/b762af24-c420-4163-9c17-a337a246ff2f'],'C','O link do iFood está no perfil do Google; não deu para abrir a loja e ver se está ativa'),
'l6':(NC,NC,NC,'Sim: o link do perfil no Google abre o WhatsApp',NC,['http://wa.me/12996023566'],'A','O link do WhatsApp foi cadastrado sem o 55, então pode não abrir'),
'l8':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'l9':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'l10':('@theburghouse_','Sim',NC,'WhatsApp aparece como contato no cardápio','Sim: Cardápio Web',['https://app.cardapioweb.com/the_burg_house',IF+'the-burg-house---hamburgueria-campo-dos-alemaes/e3cd0d70-10e6-48de-9c2a-4108351954b0'],'B',''),
'l12':(NC,NC,NC,NC,NC,['https://www.facebook.com/praiadoacaisjc/'],'D','Tem página no Facebook, que pede login para abrir'),
'l13':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'm1':(NC,NC,NC,NC,NC,['https://www.informecadastral.com.br/cnpj/emerson-reginaldo-leandro-33480428000138'],'D','O CNPJ com esse nome e endereço consta como baixado: pode ter fechado'),
'm2':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'm4':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'm5':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google, sem telefone'),
'm6':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'm7':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'm8':('@donaceliarestaurantesjc',NC,NC,NC,'Sim: Anota AI',['https://app.anota.ai/marmitaria-dona-celia-1','https://www.instagram.com/donaceliarestaurantesjc/'],'B','O link do Anota AI está no perfil do Google; a página bloqueou minha leitura'),
'm10':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'm11':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'm12':('@marmitamineira',NC,NC,'WhatsApp aparece como contato no cardápio','Sim: Cardápio Web',['https://app.cardapioweb.com/casa_mineira_marmitaria'],'B','Existe também o perfil @casamineiramarmitaria'),
'r1':('@restaurantebatian.oficial',NC,NC,'Sim: "Peça" e link do WhatsApp na bio',NC,['https://www.instagram.com/restaurantebatian.oficial/'],'A','O Google mostra "Pedir on-line", mas não deu para ver para onde leva. Confirmar'),
'r4':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google'),
'r6':(NC,NC,NC,NC,NC,['https://www.restauranteav.com.br/','https://www.facebook.com/p/Restaurante-Avenida-100066776566357/'],'D','O site abriu em branco. O Google mostra "Pedir on-line", sem dar para ver para onde leva'),
'r7':('@cozinha.careca','Sim',NC,'Sim: o pedido do cardápio vai para o WhatsApp','Sim: OlaClick',['https://restaurantecozinhadocareca.ola.click/products',IF+'cozinha-do-careca-parque-industrial/dbc2ae76-d861-44c0-a971-d3758e7f96a5','https://www.ospaparazzi.com/coluna-social/sjc/cozinha-do-careca'],'B','Com 3.060 avaliações, talvez não seja "pequeno"'),
'r8':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google com segurança; há outros "Cheiro Verde"'),
'r9':(NC,NC,NC,NC,NC,['https://www.facebook.com/restaurantesantaedwirges/'],'D','Há um possível Instagram, @santaedwigess, não confirmado'),
'r10':('@restaurantemogiana',NC,NC,'WhatsApp aparece como contato; pedido não confirmado',NC,['https://www.instagram.com/restaurantemogiana/'],'D','Li a bio só pelo resumo da busca. Pode ser grupo A'),
'r11':('@mattos_salgados',NC,NC,'WhatsApp aparece como contato no site','Sim: sistema próprio no site',['https://www.mattossalgados.com.br/','https://anota.mattossalgados.com.br/mattossalgados'],'B','O sistema de pedido estava fora do ar em 01/01/2027'),
'r12':(NC,NC,NC,NC,NC,[],'D','Só encontrei o perfil no Google com segurança'),
'r13':('@anordestinarestaurant','Sim','Sim','Sim: link "Retirada no Restaurante" no Linktree',NC,['https://linktr.ee/anordestinarestaurante'],'A','Também vende por iFood e 99Food'),
}
T={'l':'Lanchonete/hamburgueria','m':'Marmitaria','r':'Restaurante'}
R=[]
for k,d in D.items():
    s=S[k]; e=s['end']; b=re.sub(r', 12\d{3}-\d{3}.*','',e); b=re.sub(r', São José dos Campos.*','',b).split(' - ',1)[-1].strip(' ,')
    b={'31 de - março':'Conj. Res. 31 de Março','Jardim America':'Jardim América'}.get(b,b)
    R.append([s.get('h1') or s['n'],b,T[k[0]],d[0],(s.get('tel') or NC).replace('+55 ','').strip(),int(s['aval'].replace('.','')) if s.get('aval') else NC,*d[1:5],d[6],d[7],['https://www.google.com/maps/place/data=!4m2!3m1!1s'+s['id']]+d[5]])
assert len(R)==30
json.dump(R,open('/tmp/claude-0/s/048360681891/scratchpad/lev/final.json','w'),ensure_ascii=False)
W=Workbook();w=W.active;w.title='30 negócios'
H=['Nome','Bairro','Tipo','Instagram','Telefone','Avaliações no Google','iFood','99Food','Pedido pelo WhatsApp','Cardápio online com pedido','Grupo','Observação','Google Maps','Prova 1','Prova 2','Prova 3']
B=Side(style='thin',color='D9D4CC');C={'A':'DDEFD9','B':'FBE3D3','C':'FFF2C6','D':'ECEAE6'}
def cab(ws,h,r=1):
    for i,x in enumerate(h,1):
        c=ws.cell(r,i,x);c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='2B211C');c.alignment=Alignment(wrap_text=True,vertical='center')
cab(w,H)
for i,r in enumerate(R,2):
    for j,x in enumerate(r[:12],1):w.cell(i,j,x)
    for j,u in enumerate(r[12],13):
        c=w.cell(i,j,u);c.hyperlink=u;c.font=Font(color='1F5FBF',underline='single')
    for j in range(1,17):
        c=w.cell(i,j);c.border=Border(bottom=B);c.alignment=Alignment(wrap_text=j<13,vertical='top',horizontal='center' if j==11 else 'left')
    w.cell(i,11).fill=PatternFill('solid',fgColor=C[r[10]]);w.cell(i,11).font=Font(bold=True);w.cell(i,1).font=Font(bold=True);w.cell(i,6).number_format='#,##0'
for j,x in enumerate([32,24,18,24,18,12,15,15,30,26,8,42,28,28,28,28],1):w.column_dimensions[L(j)].width=x
w.freeze_panes='B2';w.auto_filter.ref=f'A1:P{len(R)+1}'
z=W.create_sheet('Resumo');cab(z,['Grupo','O que significa','Total','%','Lanchonetes','Marmitarias','Restaurantes'])
G={'A':'Pede pelo WhatsApp e não achei cardápio com pedido','B':'Já tem cardápio com pedido ou sistema','C':'Só iFood/99Food','D':'Não deu para confirmar'}
for i,(g,t) in enumerate(G.items(),2):
    z.append([g,t,f"=COUNTIF('30 negócios'!K$2:K$31,A{i})",f'=C{i}/C$6']+[f"=COUNTIFS('30 negócios'!K$2:K$31,$A{i},'30 negócios'!C$2:C$31,\"{x}\")" for x in T.values()]);z.cell(i,4).number_format='0.0%';z.cell(i,1).fill=PatternFill('solid',fgColor=C[g])
z.append(['Total','','=SUM(C2:C5)','=SUM(D2:D5)','=SUM(E2:E5)','=SUM(F2:F5)','=SUM(G2:G5)']);z['D6'].number_format='0.0%'
for c in z[6]:c.font=Font(bold=True)
z['A8']='Grupo A com mais avaliações (a amostra só tem 4)';z['A8'].font=Font(bold=True);cab(z,['Posição','Nome','Avaliações','','Bairro'],9)
A=sorted([r for r in R if r[10]=='A'],key=lambda r:-r[5])
for i,r in enumerate(A,1):z.append([i,r[0],r[5],None,r[1]])
for j,x in enumerate([10,52,12,10,24,14,14],1):z.column_dimensions[L(j)].width=x
m=W.create_sheet('Como foi feito')
for t in ['Coleta em 01/01/2027, só com informação pública. Ninguém foi contatado.',
'Seleção: 36 buscas no Google Maps em 6 pontos da Zona Sul. Em cada categoria, a ordem foi sorteada por computador e entraram os primeiros que cumpriam os critérios.',
'Saíram: endereço fora da Zona Sul, tipo errado, rede, franquia ou suspeita de rede pelo nome (como K Pricho S. J. Campos/Sul e Brutus Burguer), e perfis sem telefone e sem avaliação (Marmitaria da Estrela e Marmitex da Selminha).',
'"Restaurante pequeno": o tamanho não é informação pública, então não deu para medir.',
'iFood e 99Food bloquearam a consulta direta. "Sim" quer dizer que achei o link da loja na busca ou na página do próprio negócio. "Não confirmado" NÃO quer dizer que o negócio não está lá.',
'O Instagram limitou a quantidade de perfis abertos. Parte das informações veio do resumo que aparece na busca.',
'O botão "Pedir on-line" do Google pediu verificação de robô e não foi aberto. Sozinho, ele não contou como prova.',
'Número de celular no Google, sozinho, não contou como prova de pedido pelo WhatsApp.',
'O grupo A quer dizer "não achei cardápio com pedido", e não "não tem".']:m.append([t])
m.column_dimensions['A'].width=120
for r in m:r[0].alignment=Alignment(wrap_text=True,vertical='top')
W.save('levantamento-alimentacao-zona-sul.xlsx')
from collections import Counter;print(Counter(r[10] for r in R),Counter((r[2],r[10]) for r in R))
for r in R:print('|'.join(map(str,r[:12])))
