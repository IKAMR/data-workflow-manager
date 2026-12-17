"""Pure aggregate presentation. Counts are mutually exclusive except text total."""
CATEGORY_LABELS = {
    'indexed':'Med indeksert tekst', 'limited':'Begrenset tekstuttrekk',
    'unsupported':'Format ikke støttet','protected':'Beskyttet',
    'empty':'Tomt tekstresultat','error':'Fil-/ekstraksjonsfeil',
    'timeout':'Tidsavbrudd','too_large':'For stor fil','blocked':'Blokkert mappe',
    'pending':'Venter / gjenstående',
}
COLORS = {
    'indexed':'#41976a','limited':'#75b891','unsupported':'#e2b34e',
    'protected':'#df9151','empty':'#a1a1aa','error':'#dc4545',
    'timeout':'#b85e5e','too_large':'#b7a368','blocked':'#9474a3','pending':'#829bb3',
}

def document_summary(data):
    if data.get('state') in ('not_started','recovery') or data.get('done') is None:
        return None
    values={k:data.get(k) for k in ('total','done','indexed','pending')}
    if any(type(v) is not int or v<0 for v in values.values()):
        return None
    counts=data.get('counts',{})
    if not isinstance(counts,dict) or any(k not in CATEGORY_LABELS or type(v) is not int or v<0 for k,v in counts.items()):
        return None
    if (sum(counts.values())!=values['total'] or values['done']+values['pending']!=values['total']
            or counts.get('pending',0)!=values['pending']
            or counts.get('indexed',0)+counts.get('limited',0)!=values['indexed']):
        return None
    return {**values,'counts':counts.copy(),'state':data.get('state')}

def fmt(value):
    return f'{value:,}'.replace(',',' ') if type(value) is int and value>=0 else 'Ukjent'

def percent(n,total):
    return f'{100*n/total:.2f} %'.replace('.',',') if type(n) is int and type(total) is int and 0<=n<=total and total>0 else '–'

def status_role(observation,current_policy=''):
    if not observation or observation.historical or (current_policy and observation.policy_key and current_policy!=observation.policy_key):
        return 'neutral'
    label=observation.label.casefold()
    if observation.kind=='execution': return 'neutral'
    if 'ekstraksjonsfeil' in label or 'gjennomgått – med feil' in label: return 'warning'
    if 'begrenset' in label or 'stoppet' in label: return 'limited'
    if 'ikke verifisert' in label or 'skadet' in label or 'feilet' in label: return 'error'
    if 'utdatert' in label or 'gjenoppretting' in label: return 'warning'
    if 'verifisert' in label: return 'success'
    return 'neutral'
