"""Descriptive ranks only; never fits or retunes PCVI."""
from decimal import Decimal
import math
VERSION='pive-calibration-1.0'
def ranks(values):
    order=sorted(range(len(values)),key=lambda i:values[i]);result=[0.0]*len(values);i=0
    while i<len(order):
        j=i+1
        while j<len(order) and values[order[j]]==values[order[i]]:j+=1
        average=(i+1+j)/2
        for k in range(i,j):result[order[k]]=average
        i=j
    return result

def rank_patterns(rows):
    if len(rows)<20:return {'available':False,'reason':'AT_LEAST_20_RETAINED_COMPARABLE_INDEPENDENT_REAL_TESTS_REQUIRED','n':len(rows),'spearman':None,'ordering_disagreement':None}
    x=[Decimal(str(r['pcvi'])) for r in rows];y=[Decimal(str(r['contribution_minor'])) for r in rows];rx=ranks(x);ry=ranks(y);mean=(len(rows)+1)/2
    numerator=sum((a-mean)*(b-mean) for a,b in zip(rx,ry));denominator=math.sqrt(sum((a-mean)**2 for a in rx)*sum((b-mean)**2 for b in ry));concordant=discordant=tied=0
    for i in range(len(rows)):
        for j in range(i):
            product=(x[i]-x[j])*(y[i]-y[j])
            if product>0:concordant+=1
            elif product<0:discordant+=1
            else:tied+=1
    return {'available':True,'n':len(rows),'spearman':round(numerator/denominator,8) if denominator else None,'constant_input':not bool(denominator),'concordant_pairs':concordant,'discordant_pairs':discordant,'tied_pairs':tied,'ordering_disagreement':round(discordant/(concordant+discordant),8) if concordant+discordant else None,'interpretation':'Exploratory ordering only. No prediction, success probability, causal claim, currency forecast error or fitted model.'}
