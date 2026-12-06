# The 2026 delimitation bills: what they say

A neutral summary of the bills this project simulates, as of **7 December 2026**. Claims are attributed to sources. Where sources disagree, the disagreement is noted. The bill texts themselves were not available to us; this summary relies on PRS Legislative Research, Wikipedia, Al Jazeera, PTI/ThePrint and a Substack explainer (links at the end). Please check the official texts before citing any detail.

## Two packages

| | April 2026 package | November–December 2026 package |
|---|---|---|
| Constitution amendment | Constitution (131st Amendment) Bill, 2026 | Constitution (132nd Amendment) Bill, 2026 |
| Companion bills | Delimitation Bill, 2026; Union Territories Laws (Amendment) Bill, 2026 | Delimitation (Second) Bill, 2026; Union Territories Laws (Amendment) Second Bill, 2026 |
| Lok Sabha vote | 17 Apr 2026: 298 for, 230 against. Short of the two-thirds special majority, so negatived (PRS). | 1 Dec 2026: 363 for, 166 against (Substack, Wikipedia) |
| Rajya Sabha vote | — | 3 Dec 2026: 177 for, 65 against (Substack, Wikipedia) |
| Status | Withdrawn 30 Nov 2026 (PRS) | Needs ratification by at least half of the state legislatures (Art. 368(2) proviso), then Presidential assent. Pending as of 7 Dec 2026 (Wikipedia). |

## What the 132nd Amendment package does (as summarised by PRS)

* **Seats per state:** at the first delimitation after commencement, every state's and UT's Lok Sabha seats rise by **50%**, with odd numbers rounded up. The House goes from 543 to **824** (792 from states, 32 from UTs). The constitutional caps rise to 850 Lok Sabha seats and 650 assembly seats. Some reports describe the House as "about 850" or "56.5% bigger"; that figure is the cap, not the projected size.
* **State shares are frozen until 2051.** Seat allocation among states stays on the existing (1971-census-based) distribution, so the bill does not reallocate seats by population.
* **Boundaries inside each state** are redrawn by a Delimitation Commission using the latest census published when the amendment comes into force. The Delimitation (Second) Bill fixes this as the **2011 Census** (PRS, Al Jazeera, Substack).
* **Assemblies** also grow by 50%, for example UP from 403 to 605. PRS notes this conflicts with the existing rule that assembly seats be an integral multiple of the state's Lok Sabha seats.
* **Women's reservation** (the 2023 Act) is de-linked from the next census. It takes effect after this delimitation, and seat rotation is delegated to the Commission (PRS).

### Seats per state used in this project

| State/UT | 2024 | Bill | State/UT | 2024 | Bill |
|---|---:|---:|---|---:|---:|
| Uttar Pradesh | 80 | 120 | Jharkhand | 14 | 21 |
| Maharashtra | 48 | 72 | Assam | 14 | 21 |
| West Bengal | 42 | 63 | Punjab | 13 | 20 |
| Bihar | 40 | 60 | Chhattisgarh | 11 | 17 |
| Tamil Nadu | 39 | 59 | Haryana | 10 | 15 |
| Madhya Pradesh | 29 | 44 | Delhi | 7 | 11 |
| Karnataka | 28 | 42 | Jammu & Kashmir | 5 | 8 |
| Gujarat | 26 | 39 | Uttarakhand | 5 | 8 |
| Andhra Pradesh | 25 | 38 | Himachal Pradesh | 4 | 6 |
| Rajasthan | 25 | 38 | 2-seat states/UTs (AR, GA, MN, ML, TR, DNH&DD) | 2 | 3 |
| Odisha | 21 | 32 | 1-seat states/UTs (MZ, NL, SK, AN, CH, LA, LD, PY) | 1 | 2 |
| Kerala | 20 | 30 | Telangana | 17 | 26 |
| **Total** | **543** | **824** | | | |

Source: PRS Table 1. The 1.5× rule (odd counts rounded up) is checked in `data/reference/states.csv`.

## The Delimitation Commission (Delimitation (Second) Bill, per PRS)

* **Chairperson:** a serving or former Supreme Court judge, **appointed by the central government**, which also fixes the Commission's term.
* **Members:** the Chief Election Commissioner, or an Election Commissioner nominated by the CEC, and the State Election Commissioner of the state concerned.
* **Associate members (non-voting):** five Lok Sabha MPs and five MLAs from each state, nominated by the respective Speakers.
* **Process:** the Commission aims for geographically compact constituencies with regard to physical features and administrative units, keeps each assembly constituency wholly within one Lok Sabha constituency, publishes draft proposals, holds public sittings, then finalises.
* **Population equality:** constituencies "should have roughly the same population" (Articles 81, 82 and 170). The bill summaries we read give **no numeric tolerance**.
* **Courts:** Article 329(a) bars courts from questioning delimitation laws and orders. In *Kishorchandra Chhanganlal Rathod v. Union of India* (23 July 2024) the Supreme Court held that this bar is not absolute where an order is manifestly arbitrary (as reported in the video's fact-check sheet and by Onmanorama).

## Arguments reported for and against (attributed)

**For:**
* The BJP said the bill is a step towards "inclusive democracy".
* A uniform 50% increase preserves every state's share, which answers southern states' fears of losing seats to faster-growing northern states (PRS, Calling Attention). The DMK and NCP(SP) moved to support it after this change.
* It operationalises one-third reservation for women.

**Against:**
* Opposition leaders, including Rahul Gandhi and Mallikarjun Kharge, said the Commission's composition is not independent of the government and that boundaries could be drawn to favour the ruling party.
* Critics including Manish Tewari and Shashi Tharoor objected to using 2011 data while the 2027 census is under way.
* PRS notes the freeze entrenches unequal per-capita representation. For example, Tamil Nadu is ~32% over-represented relative to population and Bihar ~22% under-represented.
* Yogendra Yadav and Prashant Bhushan called for a bipartisan appointment process and clear rules on compactness and administrative boundaries (PTI, 29 Nov 2026).

**Research on past exercises:** a February 2026 working paper by Lakshmi Iyer and co-authors, using constituency data from 23 states, found India's past delimitation process to be largely politically neutral. That paper covers earlier commissions, not this one.

## Why this matters for this project

The bill fixes **how many** seats each state gets, so the only political variable left is **where the lines are drawn inside each state**. This project measures how much the outcome can move on that variable alone, holding every vote fixed.

## Sources

* PRS Legislative Research, [The Constitution (131st Amendment) Bill, 2026](https://prsindia.org/billtrack/the-constitution-131st-amendment-bill-2026) and [The Delimitation (Second) Bill, 2026](https://prsindia.org/billtrack/the-delimitation-second-bill-2026)
* Wikipedia, [Constitution (132nd Amendment) Bill, 2026](https://en.wikipedia.org/wiki/Constitution_(132nd_Amendment)_Bill,_2026) and [Constitution (131st Amendment) Bill, 2026](https://en.wikipedia.org/wiki/Constitution_(131st_Amendment)_Bill,_2026)
* Al Jazeera, [India to increase Lok Sabha seats by 50%: what will be its implications?](https://www.aljazeera.com/news/2026/11/29/india-to-increase-lok-sabha-seats-by-50-percent-what-are-the-implications) (29 Nov 2026)
* Calling Attention (Substack), [The Arithmetic of Delimitation: How Parliament passed the 2026 Bills](https://callingattention.substack.com/p/the-arithmetic-of-delimitation-how) (5 Dec 2026)
* PTI via ThePrint, [Delimitation could alter poll outcomes without vote shift, enable gerrymandering: Yogendra Yadav](https://theprint.in/india/delimitation-could-alter-poll-outcomes-without-vote-shift-enable-gerrymandering-yogendra-yadav/3112605/) (29 Nov 2026)
* Onmanorama, [Delimitation and gerrymandering: how redrawing constituency boundaries can influence elections](https://www.onmanorama.com/news/india/2026/12/01/delimitation-and-gerrymandering-how-redrawing-constituency-boundaries-can-influence-elections.amp.html) (1 Dec 2026)
* Lakshmi Iyer et al., [Political influence working paper](https://sites.nd.edu/lakshmi-iyer/files/2026/03/IWO_Political-Influence_Feb2026_Full.pdf) (Feb 2026)
