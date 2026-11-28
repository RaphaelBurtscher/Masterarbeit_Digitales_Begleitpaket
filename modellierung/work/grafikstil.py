"""Gemeinsamer Grafikstil: schwarze Schrift und Legenden unterhalb."""
import matplotlib
from matplotlib.figure import Figure
from matplotlib.text import Text
from matplotlib.legend import Legend
import matplotlib.pyplot as plt
plt.rcParams.update({'text.color':'black','axes.labelcolor':'black','axes.edgecolor':'black','xtick.color':'black','ytick.color':'black','legend.labelcolor':'black','font.size':11,'savefig.dpi':300,'pdf.fonttype':42})
_original=Figure.savefig
def _save(self,*args,**kwargs):
 if not getattr(self,'_stil_geprueft',False):
  for t in self.findobj(Text):
   # Keep contrast text in coloured correlation cells legible.
   if matplotlib.colors.to_rgba(t.get_color())[:3] != (1.,1.,1.):t.set_color('black')
  legends=[];seen=set()
  for leg in self.findobj(Legend):
   for h,t in zip(leg.legend_handles,leg.get_texts()):
    if t.get_text() not in seen:legends.append((h,t.get_text()));seen.add(t.get_text())
   leg.remove()
  if legends:
   self.subplots_adjust(bottom=max(self.subplotpars.bottom,.18))
   self.legend([a for a,b in legends],[b for a,b in legends],loc='lower center',bbox_to_anchor=(.5,.015),ncol=min(4,len(legends)),frameon=False,fontsize=10)
  self._stil_geprueft=True
 return _original(self,*args,**kwargs)
Figure.savefig=_save
