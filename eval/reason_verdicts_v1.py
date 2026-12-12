"""Manual REASON verdicts for finetuned_v1 (reviewed 2026-12-12 against gold reasons and sources/*.md).
C = correct, P = partly right (core rule right but vague, misses the key condition, or adds an unsupported detail),
W = wrong (states a rule or number that the sources contradict), G = garbled (unreadable, or wrong language)."""
import csv, collections, sys
from pathlib import Path
V = {}
def put(codes, notes={}):
    for k, v in codes.items(): V[k] = (v, notes.get(k, ""))
codes = dict(zip(range(1, 201), (
 "C P C G P P C P C P "   # 1-10
 "P C W W W W W P C P "   # 11-20
 "C P W W C C W W W W "   # 21-30
 "C C P C P W P W P C "   # 31-40
 "C C W P P C W P P C "   # 41-50
 "C G P W W P W W C C "   # 51-60
 "W W C W P G C G W C "   # 61-70
 "W W W W C P G C C C "   # 71-80
 "P P P C W C W C G W "   # 81-90
 "G C P C W C P C W P "   # 91-100
 "C C C P W W P W W P "   # 101-110
 "W W C W C W P C W P "   # 111-120
 "C W P W C W W W C C "   # 121-130
 "W W G W P P C W C W "   # 131-140
 "W W W W P W W W W W "   # 141-150
 "P P C W C W W W W W "   # 151-160
 "P G W P W W W W W G "   # 161-170
 "C W C W W W W P G C "   # 171-180
 "W W C W C P W C G P "   # 181-190
 "C P C C C P G W C W"    # 191-200
).split()))
notes = {
 4:"Kannada switches to English mid-sentence", 13:"says professionals are NOT excluded if they are farmer families (wrong)",
 14:"vague 'officials in the file'", 15:"invented category rule", 16:"says owning survey-number land disqualifies",
 17:"inverts the Group D exception", 23:"inverts the Group D exception", 24:"inverts the Group D exception",
 27:"irrelevant: unauthorised horticulture", 28:"says tenancy is not enough; source allows a valid tenure agreement",
 29:"invented 7-day rule", 30:"invented 'Pay Later Rs 12,000'", 36:"premium 5%/10% wrong (source: 2% Kharif, 1.5% Rabi, 5% commercial)",
 38:"invented premium classes", 43:"repeats words, no non-payment rule", 47:"nonsense 'medical institute' crop approval",
 54:"English; about women/minor guardian, not SHG/JLG", 55:"'no mortgage required' contradicts security rule above Rs 1.6 lakh",
 57:"'no age limit' (max is 75)", 58:"promises a new card despite dues", 61:"invented tree/millet interest support",
 62:"invented 7-year dues rule", 64:"nonsense on age limit", 66:"garbled", 68:"'new card every 75 years'",
 69:"invented 'below middle income group'", 71:"no mention of legal-heir co-borrower", 72:"invented 75-85 with approval",
 73:"says guardian can apply for a minor", 74:"English; invented 3-year tenancy rule", 77:"garbled", 85:"says RTC/tenancy needed",
 87:"invented Rs 50 fee (test is free)", 89:"garbled", 90:"'you pay lab fees' (test is free)", 91:"contains a Chinese character",
 95:"invented Rs 50 + English crop list", 99:"'only tenants/sharecroppers'", 105:"off-topic land-size amount",
 106:"PM-KUSUM Component-A text in a drip-subsidy answer", 108:"PM-KUSUM text in a drip-subsidy answer", 109:"off-topic land-size amount",
 111:"invented crop exclusion list", 112:"PM-KUSUM text", 114:"PM-KUSUM text, Rs 10 lakh / 50 ha", 116:"funds/deadline instead of 7-year rule",
 119:"subsidy rates reversed (55% is small/marginal)", 122:"garbled", 124:"garbled mix", 126:"wrong component (C instead of A)",
 127:"50 HP (source: 7.5 HP)", 128:"says Component B for grid pumps (it is C)", 131:"says C is for off-grid (it is B)",
 132:"says apply under A (it is C)", 133:"garbled", 134:"B with pumps above 7.5 HP", 138:"FPO under B (it is A)",
 140:"invented 5-20 km band", 141:"B with 500 kW-2 MW (that is A)", 142:"says apply under A (it is C)", 143:"vague",
 144:"mixes A (power sale, 500 kW) into B", 146:"says C covers diesel pumps", 147:"garbled component mix", 148:"FPO under B/C (it is A)",
 149:"garbled", 150:"says C covers diesel pumps", 154:"inverted 0.5 acre logic", 156:"invented district / 7-year rule",
 157:"1 hectare (source: 1 acre)", 158:"funds instead of previous-pond rule", 159:"lining is 80% not 40% (40% is fencing)",
 160:"invented 9 years", 162:"garbled", 163:"invented Rs 12,000", 165:"1 hectare (source: 1 acre)", 166:"says not eligible under a NEEDS VERIFICATION status",
 167:"invented 5 km rule", 168:"PM-KUSUM 'Component-A' in Krishi Bhagya", 169:"invented 'general farmers need 2 acres'", 170:"garbled",
 172:"invented group rule", 174:"invented 2-acre minimum", 175:"invented 'general farmers need 2 acres'", 176:"no guideline-status caveat",
 177:"says haraka (kodo) is not eligible; it is", 179:"English answer to a Kannada question", 181:"English; invented 2 ha minimum",
 182:"off-topic, no bajra rule", 184:"says proso is not eligible and 'eight millets'", 187:"no bajra rule", 189:"garbled",
 197:"English; wrong rule", 198:"says bajra farmer is eligible", 200:"'12 millets' (source: six)",
}
put(codes, notes)
if __name__ == "__main__":
    HERE = Path(__file__).parent
    p = HERE / "results" / "finetuned_v1_reason_review.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig")))
    names = {"C":"CORRECT","P":"PARTLY","W":"WRONG","G":"GARBLED"}
    for r in rows:
        n = int(r["id"].split("-")[1]); v, note = V[n]
        r["reason_verdict"] = names[v]; r["reviewer_note"] = note
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    tot = collections.Counter(r["reason_verdict"] for r in rows); print("all", dict(tot))
    ok = [r for r in rows if "STATUS_WRONG" not in r["flags"]]
    print("status-correct rows", len(ok), dict(collections.Counter(r["reason_verdict"] for r in ok)))
    for key in ("scheme","lang"):
        print("--", key)
        for k in dict.fromkeys(r[key] for r in rows):
            c = collections.Counter(r["reason_verdict"] for r in rows if r[key]==k); n=sum(c.values())
            print(f"  {k:12} C {c['CORRECT']:3} P {c['PARTLY']:3} W {c['WRONG']:3} G {c['GARBLED']:3}  good(C+P) {100*(c['CORRECT']+c['PARTLY'])/n:.0f}%")
    both = sum(1 for r in ok if r["reason_verdict"] in ("CORRECT","PARTLY"))
    print("fully usable answers (status right AND reason C/P):", both, f"{both/2:.1f}%")
    both_c = sum(1 for r in ok if r["reason_verdict"]=="CORRECT"); print("status right AND reason CORRECT:", both_c, f"{both_c/2:.1f}%")
