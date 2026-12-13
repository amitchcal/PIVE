"""Deterministic manual-import analytics; never a processor payment ledger."""
from datetime import datetime,timedelta
from decimal import Decimal,ROUND_HALF_UP,ROUND_CEILING,localcontext
from pathlib import Path
from hashlib import sha256
from backend.domain import utc
from backend.commercial_contracts import CATEGORIES
ACQUISITION={'ad_spend','acquisition_other','sales_labour'}
VARIABLE=set(CATEGORIES)-{'fixed'}
ANALYTICS_VERSION='pive-analytics-1.0'
ANALYTICS_SHA256=sha256(Path(__file__).read_bytes()).hexdigest()
def money(amount,currency,fx):
    if currency=='INR':return amount
    exponent=0 if currency=='JPY' else 2
    return int((Decimal(amount)/Decimal(10**exponent)*Decimal(str(fx['inr_per_unit']))*100).quantize(Decimal(1),rounding=ROUND_HALF_UP))
def normalize(row):
    p=row.model_dump(mode='json')
    return p|{'amount_inr_minor':money(row.amount_minor,row.currency,p['fx']),'tax_inr_minor':money(row.tax_minor,row.currency,p['fx'])}
def ratio(a,b):return str(Decimal(a)/Decimal(b)) if b and b>0 else None
def wilson(x,n,independent):
    if not independent or not n or not 0<=x<=n:return None
    with localcontext() as c:
        c.prec=40;z=Decimal('1.95996398454');count=Decimal(n);p=Decimal(x)/count;d=1+z*z/count
        center=(p+z*z/(2*count))/d;half=z*(p*(1-p)/count+z*z/(4*count*count)).sqrt()/d
        return {'lower':str(max(Decimal(0),center-half)),'upper':str(min(Decimal(1),center+half)),'confidence':'0.95','method':'Wilson; exploratory independent visitor conversion, not business success probability'}

def analyze(plan,records,cutoff,zero_categories=(),independent=False):
    start=utc(datetime.fromisoformat(plan['starts_at']));end=utc(datetime.fromisoformat(plan['ends_at']));horizon=end+timedelta(days=plan['refund_window_days'])
    issues=[];unmatched=[];orders={};refunds=[];costs={k:0 for k in CATEGORIES};cost_seen=set();expense_seen=set();matched=[]
    visitors=set();leads=set();accounts=set();discoveries=set();proposals=set();reported=0
    rawcaptures=rawrefunds=rawcosts=spend=0;conservative=False
    rows=[r for r in records if utc(datetime.fromisoformat(r['occurred_at']))<=cutoff]
    for p in rows:
        at=utc(datetime.fromisoformat(p['occurred_at']));kind=p['kind']
        if kind=='capture':rawcaptures+=p['amount_inr_minor']
        if kind=='refund':rawrefunds+=p['amount_inr_minor']
        if kind=='cost':
            rawcosts+=p['amount_inr_minor']
            if p['category'] in ACQUISITION:spend+=p['amount_inr_minor']
        problems=[]
        if p.get('cohort_ref') and p['cohort_ref']!=plan['cohort_id']:problems.append('COHORT_MISMATCH')
        if p.get('offer_ref') and p['offer_ref']!=plan['offer_id']:problems.append('OFFER_VERSION_MISMATCH')
        latest=end if kind in {'capture','traffic','intent'} or kind=='cost' and p['category'] in ACQUISITION else cutoff
        if not start<=at<=latest:problems.append('OUTSIDE_PREREGISTERED_WINDOW')
        if p['campaign_key']!=plan['campaign_key'] and not (kind=='refund' and not p['campaign_key']):problems.append('UNMATCHED_CAMPAIGN')
        if problems:unmatched.append({'event_ref':p['event_ref'],'kind':kind,'reasons':problems});continue
        matched.append(p)
        if kind=='traffic':
            reported+=p.get('reported_visitors') or 0
            if p['qualified']:
                visitors.update(p['visitor_refs']);leads.update(p['lead_refs']);accounts.update(p['account_refs']);discoveries.update(p['discovery_refs']);proposals.update(p['proposal_refs'])
        if kind=='capture':
            if p['order_ref'] in orders:issues.append('DUPLICATE_ORDER_CAPTURE')
            else:orders[p['order_ref']]={'capture':p,'refunds':[]}
        if kind=='refund':refunds.append(p)
        if kind=='cost':
            key=(p['expense_ref'],p['category'])
            if key in expense_seen:issues.append('DUPLICATE_EXPENSE_ALLOCATION');continue
            expense_seen.add(key);cost_seen.add(p['category']);costs[p['category']]+=p['amount_inr_minor'];conservative|=p['costs_basis']=='conservative_estimate'
    for p in refunds:
        order=orders.get(p['order_ref'])
        if not order:unmatched.append({'event_ref':p['event_ref'],'kind':'refund','reasons':['ORIGINAL_CAPTURE_MISSING_OR_UNATTRIBUTED']});continue
        cap=order['capture']
        if utc(datetime.fromisoformat(p['occurred_at']))<utc(datetime.fromisoformat(cap['occurred_at'])):issues.append('REFUND_PRECEDES_CAPTURE')
        if p['currency']!=cap['currency'] or p.get('fx')!=cap.get('fx'):issues.append('REFUND_ORIGINAL_CURRENCY_OR_BOOKED_FX_MISMATCH')
        order['refunds'].append(p)
    gross=refunded=tax=refunded_tax=reservation_cash=0;buyer_revenue={};buyer_new={}
    for order in orders.values():
        cap=order['capture'];rr=order['refunds'];r=sum(p['amount_inr_minor'] for p in rr);rt=sum(p['tax_inr_minor'] for p in rr)
        if sum(p['amount_minor'] for p in rr)>cap['amount_minor'] or sum(p['tax_minor'] for p in rr)>cap['tax_minor']:issues.append('OVER_REFUND_OR_TAX_REFUND')
        if sum(p['amount_minor'] for p in rr)==cap['amount_minor'] and sum(p['tax_minor'] for p in rr)!=cap['tax_minor']:issues.append('FULL_REFUND_TAX_NOT_RECONCILED')
        if cap['payment_type']=='reservation':reservation_cash+=cap['amount_inr_minor']-r;continue
        gross+=cap['amount_inr_minor'];refunded+=r;tax+=cap['tax_inr_minor'];refunded_tax+=rt
        buyer=cap['buyer_ref'];buyer_revenue[buyer]=buyer_revenue.get(buyer,0)+cap['amount_inr_minor']-r-cap['tax_inr_minor']+rt
        buyer_new.setdefault(buyer,set()).add(cap['new_buyer'])
    net=gross-refunded-tax+refunded_tax;buyers={k for k,v in buyer_revenue.items() if v>0}
    if any(len(buyer_new[k])!=1 or None in buyer_new[k] for k in buyers):issues.append('NEW_BUYER_STATUS_UNCLASSIFIED_OR_CONFLICTING')
    new={k for k in buyers if buyer_new[k]=={True}}
    if not discoveries<=accounts or not proposals<=discoveries:issues.append('B2B_DISCOVERY_PROPOSAL_POPULATION_MISMATCH')
    b2b=plan['product_type']=='b2b_service';population=accounts if b2b else visitors
    if not buyers<=population:issues.append('PAID_BUYERS_NOT_IN_QUALIFIED_EXPOSURE')
    zeros=set(zero_categories)
    if any(costs[k]>0 and k in zeros for k in CATEGORIES):issues.append('ZERO_COST_DECLARATION_CONFLICT')
    missing=sorted(VARIABLE-cost_seen-zeros);known=not missing
    acquisition=sum(costs[k] for k in ACQUISITION);acquisition_known=not (ACQUISITION-cost_seen-zeros)
    contribution=net-sum(costs[k] for k in VARIABLE) if known else None
    fixed_known='fixed' in cost_seen or 'fixed' in zeros;break_even=None
    if fixed_known and buyers and contribution is not None and contribution>0:break_even=int((Decimal(costs['fixed'])*len(buyers)/contribution).to_integral_value(rounding=ROUND_CEILING))
    adequate=len(accounts)>=plan['min_accounts'] and len(discoveries)>=plan['min_discoveries'] and len(proposals)>=plan['min_proposals'] if b2b else len(visitors)>=plan['min_visitors']
    success=bool(adequate and len(buyers)>=plan['min_buyers'] and contribution is not None and contribution>0)
    conversion_ok=not b2b and buyers<=visitors
    new_known=not any('NEW_BUYER' in s for s in issues)
    stop=[]
    if spend>=plan['budget_minor']:stop.append('AUTHORIZED_SPEND_CAP_REACHED')
    if cutoff>=end:stop.append('EXPERIMENT_WINDOW_ENDED')
    return {'currency':'INR','reporting_policy':'original-booked-rate refunds; half-up INR paise; reservations excluded prospectively','cutoff_at':cutoff.isoformat(),'reported_capture_minor':rawcaptures,'reported_refund_minor':rawrefunds,'reported_cost_minor':rawcosts,'unattributed_capture_minor':rawcaptures-sum(o['capture']['amount_inr_minor'] for o in orders.values()),'unattributed_refund_minor':rawrefunds-sum(r['amount_inr_minor'] for o in orders.values() for r in o['refunds']),'captured_sales_minor':gross,'refunded_sales_minor':refunded,'net_included_tax_minor':tax-refunded_tax,'net_revenue_minor':net,'reservation_net_cash_minor':reservation_cash,'independent_net_paid_buyers':len(buyers),'net_buyer_refs':sorted(buyers),'new_buyer_count':len(new) if new_known else None,'qualified_visitors':len(visitors),'qualified_leads':len(leads),'target_accounts':len(accounts),'discoveries':len(discoveries),'proposals':len(proposals),'reported_unqualified_visitors':reported,'costs_by_category':costs,'missing_cost_categories':missing,'costs_documented':known,'cost_basis':'conservative_estimate' if conservative else 'actual','acquisition_minor':acquisition if acquisition_known else None,'contribution_minor':contribution,'contribution_ratio':ratio(contribution,net) if contribution is not None else None,'cac_minor':ratio(acquisition,len(new)) if acquisition_known and new_known else None,'conversion':ratio(len(buyers),len(visitors)) if conversion_ok else None,'conversion_wilson_95':wilson(len(buyers),len(visitors),independent and conversion_ok),'roas':ratio(net,costs['ad_spend']) if 'ad_spend' in cost_seen or 'ad_spend' in zeros else None,'break_even_buyers':break_even,'sample_sufficient':adequate,'prospective_success_observed':success,'refund_window_closed':cutoff>=horizon,'unmatched_records':unmatched,'quality_issues':sorted(set(issues)),'stop_required':stop,'external_campaign_stopped_by_application':False,'population_note':'Public/aggregate analytics counts do not become qualified unique exposure without checked pseudonymous records.'}
