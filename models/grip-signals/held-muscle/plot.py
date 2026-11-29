"""Plot each participant's paired error difference from the published forecast file."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
from score import participant_errors

HERE=Path(__file__).resolve().parent

def main():
    with np.load(HERE/"forecasts.npz",allow_pickle=False) as f:
        ids=f["source_trial_ids"]
        methods={k.removeprefix("forecast_"):f[k] for k in f.files if k.startswith("forecast_")}
        people=participant_errors(ids,f["measured_log_relative_rms"],methods,np.ones(len(ids),bool))
    fig,axes=plt.subplots(1,2,figsize=(9.1,4.2),sharey=True)
    fig.subplots_adjust(left=.19,right=.96,top=.79,bottom=.23,wspace=.19)
    pairs=[("recurrent","compact","Recurrent update minus compact"),("development_blend","persistence_with_clock_fallback","Blend minus last reading")]
    series=[[v[a]-v[b] for v in people.values()] for a,b,_ in pairs]
    scale=max(.01,max(abs(x) for values in series for x in values)*1.17)
    for axis,(_,_,title),values in zip(axes,pairs,series,strict=True):
        axis.axvline(0,color="#344745",lw=1,zorder=1)
        axis.axhline(3.5,color="#c3ceca",lw=.8)
        axis.grid(axis="x",color="#e4e9e6",lw=.65,zorder=0)
        for y,v in enumerate(values):
            color="#146b59" if v<0 else "#aa5130"
            axis.plot([0,v],[y,y],color=color,lw=1.8,zorder=2)
            axis.plot(v,y,marker="o",color=color,ms=5.5,zorder=3)
        axis.set_title(title,loc="left",fontsize=11,fontweight="bold",pad=12)
        axis.set_xlim(-scale,scale);axis.xaxis.set_major_locator(MaxNLocator(5))
        axis.tick_params(length=0,pad=6,labelsize=9)
        for sp in ("top","right","left"):axis.spines[sp].set_visible(False)
        axis.spines["bottom"].set_color("#98aaa3")
    axes[0].set_yticks(range(len(people)),[("Grasping Box" if lab==0 else "WAY")+"  "+str(p) for lab,p in people])
    axes[0].invert_yaxis()
    fig.text(.03,.94,"Muscle forecast error for each person",fontsize=16,fontweight="bold",color="#193c32")
    fig.text(.19,.095,"Difference in mean absolute error, log-relative muscle signal",fontsize=10)
    fig.text(.19,.04,"Points left of zero favour the first method in each title.",fontsize=9,color="#475b54")
    fig.savefig(HERE/"person-errors.png",dpi=155,facecolor="white",metadata={"Title":"Paired muscle forecast errors"})
    plt.close(fig)

if __name__=="__main__":main()
