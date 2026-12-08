from pathlib import Path
import pandas as pd,numpy as np,matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
B=Path(__file__).resolve().parent; O=B.parent/'figures';O.mkdir(exist_ok=True)
DATA=B.parent/'results'
import json
J=json.loads((DATA/'selection_totals.json').read_text())
W=pd.read_csv(DATA/'corpus_workflow.csv')
subs=pd.read_csv(DATA/'selected_by_subreddit.csv').set_index('subreddit')['count'].sort_values()
colors=['#28669d','#dd6b22','#7d65a8','#3a9990','#8c939e']; phases=['During use','Taper/reduction','After cessation','Unclear','Multiple phases'];dirs=['Favorable','Unfavorable','Mixed','Stable','Other/atypical'];status=['High/abnormal','Normal','Diagnosis/history','Low/atypical','Unclear','Mixed/atypical','Abnormal unspecified','Numerical only']
D=pd.read_csv(DATA/'direction_by_phase.csv',index_col=0).loc[phases,dirs]
S=pd.read_csv(DATA/'status_counts.csv',index_col=0)['count'].loc[status]
assert D.to_numpy().sum()==J['change_count'] and S.sum()==J['status_count']
assert J['change_count']+J['status_count']==J['main_count'] and J['main_count']+J['separate_count']==J['selected_count']
assert subs.sum()==J['selected_count']==int(W['count'].iloc[-1])
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#303943','axes.titlesize':12,'axes.titleweight':'bold','figure.facecolor':'white','axes.axisbelow':True})
def save(f,name):
 f.savefig(O/(name+'.png'),dpi=300,bbox_inches='tight',facecolor='white');f.savefig(O/(name+'.pdf'),bbox_inches='tight',facecolor='white');plt.close(f)
f,(a,b)=plt.subplots(1,2,figsize=(12,5.7),gridspec_kw={'width_ratios':[1,1.25]});f.suptitle('Corpus acquisition and narrative selection',fontweight='bold',fontsize=16);a.set_title('A  |  Screening workflow',loc='left');a.set(xlim=(0,1),ylim=(0,1));a.axis('off');ys=np.linspace(.90,.12,len(W));
for i,(y,(_,r)) in enumerate(zip(ys,W.iterrows())):
 if i: a.annotate('',xy=(.5,y+.058),xytext=(.5,ys[i-1]-.058),arrowprops={'arrowstyle':'->','color':'#8698a4','lw':1.2})
 a.add_patch(FancyBboxPatch((.06,y-.055),.88,.11,boxstyle='round,pad=0.006,rounding_size=.01',facecolor='#e8f0f5' if i==len(W)-1 else '#f3f6f8',edgecolor='#b4c3ce'))
 name=r.stage if i!=len(W)-1 else 'Selected narratives (+ manual records)';a.text(.5,y+.017,name,ha='center',va='center',fontsize=9);a.text(.5,y-.023,f'{r["count"]:,}',ha='center',va='center',fontweight='bold',fontsize=12)
a.text(.5,.008,'Comment coverage differs by community.',ha='center',fontsize=8,color='#536170');bars=b.barh(subs.index,subs.values,color=colors[0]);b.bar_label(bars,padding=4,fontsize=10);b.set(xlim=(0,subs.max()*1.18),xlabel='Retained narrative records',title=f'B  |  Contributing communities (n = {J["selected_count"]})');b.grid(axis='x',alpha=.18);f.tight_layout(rect=(0,0,1,.93));save(f,'Figure_1_corpus')
f,axs=plt.subplots(2,2,figsize=(13,8.6),gridspec_kw={'height_ratios':[1,1.04]});f.suptitle('Self-reported lipid outcomes',fontsize=16,fontweight='bold');a,b,c,d=axs.ravel();x=np.arange(5);v=D.sum(axis=0);bars=a.bar(x,v,color=colors,width=.7);a.bar_label(bars,padding=3);a.set(xticks=x,xticklabels=['Favorable','Unfavorable','Mixed','Stable','Other/\natypical'],ylabel='Narrative records',ylim=(0,max(v)*1.24),title=f'A  |  Longitudinal reports (n = {J["change_count"]})');a.grid(axis='y',alpha=.18)
base=np.zeros(len(D));
for j,name in enumerate(dirs): b.bar(np.arange(len(D)),D[name],bottom=base,color=colors[j],label=name);base+=D[name].values
b.set(xticks=np.arange(5),xticklabels=['During\nuse','Taper /\nreduction','After\ncessation','Unclear','Multiple\nphases'],ylabel='Narrative records',title='B  |  Timing of longitudinal reports');b.grid(axis='y',alpha=.18);b.legend(frameon=False,fontsize=8,loc='upper right')
s=S.sort_values(); bars=c.barh(s.index,s.values,color='#8c939e');c.bar_label(bars,padding=4);c.set(xlim=(0,max(s)*1.19),xlabel='Narrative records',title=f'C  |  Status/history (n = {J["status_count"]})');c.grid(axis='x',alpha=.18)
d.axis('off');d.set_title('D  |  Interpretation',loc='left');d.text(.02,.93,f'All retained records: {J["selected_count"]}\nNo documented kava/combination exposure: {J["main_count"]}\nDocumented kava/combination exposure: {J["separate_count"]}',va='top',fontsize=11,linespacing=1.6);d.text(.02,.55,'Favorable and unfavorable describe reported changes,\nnot effects attributed to kratom.\nHigh results without baseline are status, not increases.\nThe non-kava-coded subset is not confirmed monotherapy.\nConcentrated products and other confounders may be present.\nCounts are selected narratives, not prevalence.',va='top',fontsize=9.4,linespacing=1.6,color='#414c58');f.tight_layout(rect=(0,0,1,.93));save(f,'Figure_2_outcomes')
print('Rendered', list(O.iterdir()))
