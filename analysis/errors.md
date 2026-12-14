# Error analysis (AM3)

Best system: `bm25__all4__rrf__stance`. Labels are LLM-judged. Cases and bins were reviewed by the coding assistant, not by a human annotator.

Population: 272 relevant documents ranked below 20, 4 supports documents in the top 3. Sampled 30 (seed 4220).

## Bins

- **Vocabulary gap in first-stage retrieval**: 14
- **Counter-evidence buried in broad reviews or mixed-result abstracts**: 6
- **Reranker fooled by hedged support**: 4
- **Boundary-condition subpopulation ranked low**: 4
- **Qualifier read as support by the reranker**: 2

## Cases

### H01 / oa_W4402720559
- Claim: Intermittent fasting produces significantly greater weight loss than continuous calorie restriction over 12-month interventions.
- Document: Effects of Intermittent Fasting on Weight Loss and Metabolic Health
- Rank: 2; label: 1; type: supports doc in top 3
- Bin: **Reranker fooled by hedged support**. Review praising IF; reranker took 'viable alternative' as a qualification, judge saw support.

### S08 / oa_W7167247279#p0
- Claim: Microplastics accumulate in human organs, including the brain, at high and rising concentrations.
- Document: Microplastics and the Human Body: Exposure, Translocation, and the Margin-of-Exposure Question
- Rank: 3; label: 1; type: supports doc in top 3
- Bin: **Reranker fooled by hedged support**. Evidence synthesis confirming detection in tissue; reranker read missing accumulation data as a limit.

### E13 / oa_W2184533464
- Claim: Rent control raises rents in the uncontrolled part of the housing market.
- Document: Rent Regulations' Pricing Effect in the Uncontrolled Sector: An Empirical Investigation
- Rank: 3; label: 1; type: supports doc in top 3
- Bin: **Reranker fooled by hedged support**. Study confirms the claimed effect; reranker read 'effect declines over time' as a qualification.

### H01 / oa_W3016060685
- Claim: Intermittent fasting produces significantly greater weight loss than continuous calorie restriction over 12-month interventions.
- Document: The Benefits of Intermittent Fasting For Weight Loss
- Rank: 3; label: 1; type: supports doc in top 3
- Bin: **Reranker fooled by hedged support**. Review noting 'limited studies' comparing methods; hedging read as qualification. 2-vs-1 boundary case.

### H09 / oa_W4412930073
- Claim: Diets high in ultra-processed foods cause people to eat more calories and gain weight.
- Document: Ultraprocessed or minimally processed diets following healthy dietary guidelines on weight and cardiometabolic health: a randomized, crossover trial
- Rank: unranked; label: 2; type: relevant doc ranked below 20
- Bin: **Counter-evidence buried in broad reviews or mixed-result abstracts**. RCT framed around dietary guidelines; the UPF caveat is not in the opening sentences, so no counter-query matched.

### S06 / oa_W1949835922
- Claim: Cover crops simultaneously increase soil carbon storage and crop yields.
- Document: Soil carbon management in large-scale Earth system modelling: implications for crop yields and nitrogen leaching
- Rank: unranked; label: 3; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Earth-system modelling paper uses 'cropland management' and 'nitrogen leaching', not 'cover crops'.

### S02 / oa_W4406243583#p0
- Claim: Brief growth-mindset interventions reliably produce substantial improvements in overall student grade point averages across general school populations.
- Document: Teachers’ Growth Mindset, Perceived School Climate, and Perceived Parental Autonomy Support Moderate the Relationship Between Students’ Growth Mindset and Academic Achievement
- Rank: 31; label: 2; type: relevant doc ranked below 20
- Bin: **Boundary-condition subpopulation ranked low**. Context moderators (school climate, parents) limit the effect; ranked 31, just outside the reranked block.

### T06 / oa_W7105946956#p0
- Claim: Enabling multi-factor authentication blocks nearly all account takeover attempts.
- Document: Comparative analysis on the Security of Gmail Accounts with and without Multifactor Authentication
- Rank: 36; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Gmail MFA comparison phrased as attack taxonomy, not as 'MFA fails' or 'bypass'.

### S12 / oa_W4416599732
- Claim: Ocean acidification has already measurably reduced coral growth on natural reefs.
- Document: Progressive changes in coral reef communities with increasing ocean acidification
- Rank: 40; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. In-situ volcanic CO2 seep study described with 'aragonite saturation' and 'benthic communities'.

### T04 / oa_W7214152597
- Claim: Increases in social media use lead to later increases in adolescent depressive symptoms, rather than depression leading to more social media use.
- Document: Sex-specific relationships between adolescent digital media activities and mental health outcomes
- Rank: 63; label: 3; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Icelandic cohort framed as sex-specific video and gaming effects; bidirectional result appears late.

### S11 / oa_W2123917202
- Claim: Ocean acidification reduces the calcification rate of reef-building corals.
- Document: Calcification responses of symbiotic and aposymbiotic corals to near-future levels of ocean acidification
- Rank: 46; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Symbiotic vs aposymbiotic coral experiment; the qualifying nuance uses lab terminology the queries lacked.

### S02 / oa_W3015706035
- Claim: Brief growth-mindset interventions reliably produce substantial improvements in overall student grade point averages across general school populations.
- Document: Changing Learner Beliefs in South African Townships: An Evaluation of a Growth Mindset Intervention
- Rank: 57; label: 2; type: relevant doc ranked below 20
- Bin: **Boundary-condition subpopulation ranked low**. Low-resource township schools show mixed effects; a subpopulation boundary the queries did not name.

### E10 / oa_W7242014417
- Claim: Cash transfer programs stimulate local economies through consumer spending, producing large multiplier effects that benefit non-recipients.
- Document: Slackness, openness, and the anatomy of cash transfer multipliers
- Rank: 22; label: 2; type: relevant doc ranked below 20
- Bin: **Qualifier read as support by the reranker**. Model predicts high multipliers but with stated conditions; reranker tagged it supports and pushed it to 22.

### E08 / oa_W658587266
- Claim: Congestion pricing provides substantial economic benefits to businesses inside the charging zone.
- Document: The Impact of the Congestion Charge on Retail: the London Experience
- Rank: 45; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. London congestion charge retail study uses 'retail sales index', not 'business benefits'.

### S01 / oa_W4392593541
- Claim: Large-scale monoculture tree planting in high-latitude boreal and semi-arid regions consistently produces net global cooling.
- Document: Rangeland afforestation is not a natural climate solution
- Rank: 49; label: 3; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. 'Rangeland afforestation' vocabulary does not match 'boreal' or 'semi-arid monoculture' queries.

### E04 / oa_W7222948449
- Claim: Moving employees to a four-day work week without a pay cut increases their productivity.
- Document: The Effects of a Shorter Workweek on Employment, Output, and Productivity
- Rank: 79; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. France 35-hour week at constant pay; queries targeted 'four-day week' wording.

### H08 / oa_W2142092324
- Claim: Regular aerobic exercise produces a moderate reduction in depressive symptoms in adults with major depression.
- Document: Age Differences in the Effect of Physical Activity on Depressive Symptoms.
- Rank: 70; label: 2; type: relevant doc ranked below 20
- Bin: **Boundary-condition subpopulation ranked low**. Effect holds only for older adults (65-79); age boundary not in the counter-queries.

### T11 / oa_W7229409425#p0
- Claim: Banning smartphones in schools improves students' mental wellbeing.
- Document: Do school phone bans work? What 10 studies and 13 national rules show
- Rank: 38; label: 2; type: relevant doc ranked below 20
- Bin: **Counter-evidence buried in broad reviews or mixed-result abstracts**. Blog-style synthesis of 10 studies; null wellbeing findings sit below test-score results.

### T02 / oa_W7135024014
- Claim: Adopting AI code generation assistants uniformly reduces software defect rates and accelerates end-to-end pull request merge times.
- Document: AI-Assisted Collaboration: Exploring Developer Experience with GitHub Copilot and Windsurf
- Rank: 85; label: 2; type: relevant doc ranked below 20
- Bin: **Counter-evidence buried in broad reviews or mixed-result abstracts**. Developer-experience mixed-methods study; defect and merge-time caveats are not in the abstract opening.

### T03 / oa_W4315480381
- Claim: Spending more than three hours a day on social media increases teenagers' risk of depression and anxiety.
- Document: The Effects of Social Media on Adolescent Mental Health
- Rank: 22; label: 2; type: relevant doc ranked below 20
- Bin: **Qualifier read as support by the reranker**. Qualifies the 3-hour threshold (2-hour association, vulnerabilities); reranker tagged supports, ranked 22.

### E12 / oa_W7133020713#p0
- Claim: Rent control reduces the supply of rental housing.
- Document: The Economics of Rental Housing Supply and Rent Decontrol In Ontario: The Rationale for Residential Rent Controls
- Rank: 40; label: 3; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Argues supply loss comes from demand-side market failure; phrased as 'rent decontrol' and 'market failure'.

### T06 / oa_W7247798626
- Claim: Enabling multi-factor authentication blocks nearly all account takeover attempts.
- Document: A Comparative Review on: Zero-Trust Architecture with Continuous Authentication Using Biometric AI Models
- Rank: 53; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Zero-trust session hijacking argument never says 'MFA bypass' or 'MFA fails'.

### T04 / oa_W4242213110
- Claim: Increases in social media use lead to later increases in adolescent depressive symptoms, rather than depression leading to more social media use.
- Document: Social Media Use and its Impact on Adolescent Mental Health: An Umbrella Review of the Evidence
- Rank: unranked; label: 2; type: relevant doc ranked below 20
- Bin: **Counter-evidence buried in broad reviews or mixed-result abstracts**. Umbrella review of 25 reviews; directionality caveat buried in a long topical abstract.

### T05 / oa_W4414116359#p0
- Claim: Problematic social media use is a stronger predictor of adolescent depression than total time spent on social media.
- Document: Impact of Social Media on Adolescent Mental Health: A Comprehensive Study
- Rank: 98; label: 2; type: relevant doc ranked below 20
- Bin: **Counter-evidence buried in broad reviews or mixed-result abstracts**. Broad mixed-method overview; the problematic-use vs time distinction is not surfaced early.

### H08 / oa_W2199557224
- Claim: Regular aerobic exercise produces a moderate reduction in depressive symptoms in adults with major depression.
- Document: Physical Activity and Depressive Symptoms in Older Adults
- Rank: 74; label: 2; type: relevant doc ranked below 20
- Bin: **Boundary-condition subpopulation ranked low**. Older-adult sample where the PA-depression link is moderated; age boundary not queried.

### E03 / oa_W4391115824#p0
- Claim: Consumer purchase tax credits for electric vehicles are a cost-effective mechanism for reducing net vehicular carbon emissions.
- Document: Electric vehicle subsidy structure considering network externality under carbon neutrality constraints
- Rank: 59; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Game-theoretic subsidy model uses 'network externality'; no cost-per-ton vocabulary.

### T06 / oa_W7218056186
- Claim: Enabling multi-factor authentication blocks nearly all account takeover attempts.
- Document: Threat Modeling for Federated SSO and MFA Systems: STRIDE-Based Analysis of Attack Vectors
- Rank: 61; label: 2; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. STRIDE threat model of SSO/MFA attack vectors; no 'account takeover' wording in queries' style.

### S04 / oa_W2801095785#p0
- Claim: Planting cover crops increases soil organic carbon stocks in cropland.
- Document: Integrated management of a Swiss cropland is not sufficient to preserve its soil carbon pool in the long term
- Rank: 43; label: 3; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. FluxNet site study ('soil C stocks', 'intermediate crops') shows carbon loss despite cover crops.

### T03 / oa_W4242213110
- Claim: Spending more than three hours a day on social media increases teenagers' risk of depression and anxiety.
- Document: Social Media Use and its Impact on Adolescent Mental Health: An Umbrella Review of the Evidence
- Rank: unranked; label: 2; type: relevant doc ranked below 20
- Bin: **Counter-evidence buried in broad reviews or mixed-result abstracts**. Same umbrella review as T04; relevant caveat buried, ranking driven by generic topical terms.

### H07 / oa_W4392917938
- Claim: Multi-strain probiotic formulations consistently reduce depressive symptoms more than single-strain probiotics.
- Document: Assessment of optimal combinations of therapeutic probiotics for depression, anxiety, and stress
- Rank: 57; label: 3; type: relevant doc ranked below 20
- Bin: **Vocabulary gap in first-stage retrieval**. Network meta-analysis of probiotic 'combinations'; queries said 'multi-strain' vs 'single-strain'.
