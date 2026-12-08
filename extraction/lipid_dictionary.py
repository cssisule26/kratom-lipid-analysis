"""Versioned recall-oriented dictionary. Match labels are not clinical outcomes."""
import re
VERSION = 'unified-2026-12-03-v1'
# Specific primary and secondary biomarkers: boundary matching prevents wildly -> LDL.
PRIMARY = {
 'cholesterol': r'\b(?:cholesterol|cholesterols|cholestrol|cholesteral|cholestoral|cholest(er)?ol|colesterol|hypercholesterol(?:emia|aemia)|hypercholesterolemia|hypercholesterolaemia)\b',
 'ldl': r'\b(?:ldl(?:[ -]?c)?|low[\s-]+density[\s-]+lipoproteins?|bad[\s-]+cholesterol)\b',
 'hdl': r'\b(?:hdl(?:[ -]?c)?|high[\s-]+density[\s-]+lipoproteins?|good[\s-]+cholesterol)\b',
 'triglycerides': r'\b(?:triglycerides?|triglicerides?|triglyc(er)?ides?|trigs|hypertriglycerid(?:emia|aemia))\b',
 'lipids': r'\b(?:lipids?|lipid[\s-]+(?:panel|profile|levels?|test|screening)s?|dyslipid(?:emia|aemia)|hyperlipid(?:emia|aemia)|hyperlipoprotein(?:emia|aemia))\b',
 'non_hdl': r'\bnon[\s-]*hdl(?:[ -]?c)?\b',
 'vldl_idl': r'\b(?:vldl(?:[ -]?c)?|idl[ -]?c|very[\s-]+low[\s-]+density[\s-]+lipoproteins?)\b',
 'apolipoproteins': r'\b(?:apo[\s-]?[ab](?:[\s-]?1|100)?|apolipoprotein[\s-]+[ab](?:[\s-]?1|100)?)\b',
 'lpa': r'\b(?:lp\s*\(\s*a\s*\)|lipoprotein[\s-]*\(\s*a\s*\))',
 'cholesterol_ratio': r'\b(?:chol(?:esterol)?\s*[/:-]\s*hdl|hdl\s*[/:-]\s*ldl|ldl\s*[/:-]\s*hdl|atherogenic index|remnant cholesterol)\b',
 'ldl_particles': r'\b(?:ldl[\s-]?p|small dense ldl|sdldl|lipoprotein particle(?:s| count| number)?)\b',
 # These abbreviations can be ambiguous. Keep as discovery, never accept as lipid results without context.
 'chol_abbreviation': r'\b(?:chol\s*[:=]?\s*\d{2,4}|total[\s-]+chol\b|total[\s-]+cholesterol)\b',
}
MEDS = {
 'lipid_medication': r'\b(?:statins?|atorvastatin|lipitor|rosuvastatin|crestor|simvastatin|zocor|pravastatin|lovastatin|pitavastatin|fluvastatin|ezetimibe|zetia|fibrates?|fenofibrate|gemfibrozil|bempedoic acid|nexletol|pcsk9|evolocumab|repatha|alirocumab|praluent|inclisiran|leqvio|cholestyramine|colesevelam|vascepa|icosapent ethyl)\b',
}
LEGACY_LABS = r'\b(?:blood\s*work|blood[\s-]+tests?)\b'
LAB = r'\b(?:labs?|labwork|lab[\s-]+(?:work|results?|tests?|reports?|values?)|blood[\s-]+(?:panel|draw|results?|tests?)s?|blood\s*work|bloods|blood[\s-]+test(?:ing)?|(?:annual|routine|yearly|medical|recent)\s+(?:physical|checkup|check-up|check up)|biochem(?:istry|ical)?[\s-]+(?:panel|profile|test|results?)|serum[\s-]+(?:panel|profile|levels?)|fasting[\s-]+(?:panel|blood|labs?|results?)|biomarkers?|markers?|lipoprotein panel)\b'
OUTCOME = r'\b(?:high|higher|elevat\w*|abnormal|flagged|borderline|normal|healthy|perfect|optimal|within range|out of range|low|lower\w*|improv\w*|wors\w*|increas\w*|decreas\w*|drop\w*|spik\w*|skyrocket\w*|shot up|went up|went down|gone up|gone down|through the roof|off the charts|out of whack|jacked|tank\w*|doubled|halved|unchanged|stable|results?|numbers?|levels?|diagnos\w*|retest\w*|recheck\w*|follow[ -]?up|come back|came back|points?)\b'
EXPOSURE = r'\b(?:kratom|mitragyna|mitragynine|7[ -]?(?:oh|hydroxymitragynine)|feel[ -]free|extracts?|leaf powder|gpd|grams? per day|taper\w*|quit\w*|cessation|cold turkey|off\s+k|on\s+k)\b'
FIRST_PERSON = r'\b(?:i|my|me|mine|we|our)\b'
NUMERIC = r'(?<!\w)(?:\d+(?:\.\d+)?\s*(?:mg\s*/\s*dl|mmol\s*/\s*l|points?)|\d{2,4}\s*(?:->|→)\s*\d{2,4})(?!\w)'
# Additional weak discovery route: abbreviations alone are too ambiguous.
ABBR = r'\b(?:tg|tc|hdl-c|ldl-c|non-hdl-c)\s*[:=]?\s*\d+(?:\.\d+)?\b'
OLD_MULTI = {
 'cholesterol':r'\b(?:cholesterol|cholestrol|hypercholesterolemia)\b',
 'ldl':r'\b(?:ldl|low[-\s]+density\s+lipoproteins?|bad\s+cholesterol)\b',
 'hdl':r'\b(?:hdl|high[-\s]+density\s+lipoproteins?|good\s+cholesterol)\b',
 'triglycerides':r'\b(?:triglycerides?|trigs|hypertriglyceridemia)\b',
 'lipid_panel':r'\b(?:lipids?|lipid\s+panels?|dyslipidemia|blood\s*work|blood\s+tests?)\b',
}
P = {k:re.compile(v,re.I) for k,v in PRIMARY.items()}
M = {k:re.compile(v,re.I) for k,v in MEDS.items()}
OLD = {k:re.compile(v,re.I) for k,v in OLD_MULTI.items()}
L, LL, O, E, F, N, A = [re.compile(p,re.I) for p in (LAB,LEGACY_LABS,OUTCOME,EXPOSURE,FIRST_PERSON,NUMERIC,ABBR)]

def match(text):
    hits = [k for k,p in P.items() if p.search(text)]
    meds = [k for k,p in M.items() if p.search(text)]
    # Retain previous lab triggers, even if no outcome clue is present.
    broad = ['legacy_bloodwork'] if LL.search(text) else []
    if L.search(text) and (O.search(text) or N.search(text) or A.search(text)):
        broad.append('lab_plus_result_clue')
    if A.search(text) and (L.search(text) or N.search(text) or hits):
        broad.append('abbreviation_with_lab_context')
    return hits, meds, broad

def old_match(text):
    return any(p.search(text) for p in OLD.values())
