# A Dual-Stream State Space Network for Thermal and Visible Image Fusion

## Abstract

Thermal and visible image fusion aims to combine thermal radiation and texture details into a single image. We propose a dual-stream state space network that processes thermal and visible inputs separately and fuses them with a gated interaction module. The method is evaluated on two public datasets using standard fusion metrics. Experiments show that the proposed network produces visually plausible results and competitive quantitative scores. However, the evaluation is limited to existing benchmarks, and the contribution is mainly an architectural combination of a dual-stream design and a state space backbone. The method is intended for complex visual scenes, but no new scene-specific constraint or evaluation protocol is introduced. These limitations motivate the discussion in the final section.

Keywords: thermal and visible image fusion, state space model, dual-stream network, complex scenes

## 1. Introduction

Thermal and visible image fusion has been studied extensively [1], [2]. Recent methods use deep networks and attention mechanisms to preserve thermal targets and texture details [3]. State space models have recently been introduced into vision tasks, but their use in thermal-visible fusion remains an architectural choice rather than a new problem formulation.

## 2. Method

The proposed network contains an thermal branch, a visible branch, and a gated fusion module. Each branch uses a state space block. The fused feature is decoded into a single image.

Figure 1. Overview of the proposed dual-stream state space network.

## 3. Experiments

We evaluate the method on two public datasets and compare it with three fusion baselines [4], [5], [6]. The quantitative results are competitive on standard metrics. TBD: add a scene-specific evaluation and a comparison with the most recent state space fusion method.

## 4. Conclusion

We present a dual-stream state space network for thermal and visible image fusion. The results suggest that the architecture is effective on existing benchmarks. Future work should evaluate complex scenes more systematically.

## Declarations

Data availability: The data used in this study are publicly available.

Declaration of competing interest: The authors declare no competing interests.

Funding: This research received no specific grant from any funding agency.

Declaration of generative AI use: No generative AI tools were used in the preparation of this manuscript.

CRediT author contributions: Conceptualization: Mock Author; Methodology: Mock Author; Writing – original draft: Mock Author.

## References

[1] Author A. A survey of thermal and visible image fusion. 2021.
[2] Author B. Deep learning for image fusion. 2022.
[3] Author C. Attention-based thermal and visible fusion. 2023.
[4] Author D. A fusion baseline. 2022.
[5] Author E. Another fusion baseline. 2023.
[6] Author F. A recent fusion method. 2024.
