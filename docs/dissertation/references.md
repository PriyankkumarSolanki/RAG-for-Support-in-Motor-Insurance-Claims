# References (verified)

This list holds every work cited in `outline.md`, plus the statistical methods the analysis uses. It is written in Coventry University Harvard style. **Check the module's referencing guide before submission.** BibTeX versions are in `references.bib`.

**How each entry was verified (23 November 2026):** against the publisher's own metadata. Journal and ACL/ACM papers were checked through their DOI records at Crossref, NeurIPS papers on proceedings.neurips.cc, and ICLR papers on OpenReview. Every field below matches that source, unless flagged. dblp could not be used, because it answers automated requests with a bot check.

The four works first written from memory (Asai, Ji, Honovich, Lewis) are all confirmed: title, authors, venue, year and pages or identifier.

## Cited works

Asai, A., Wu, Z., Wang, Y., Sil, A. and Hajishirzi, H. (2024) 'Self-RAG: learning to retrieve, generate, and critique through self-reflection', in *The Twelfth International Conference on Learning Representations (ICLR 2024)*, oral. Available at: https://openreview.net/forum?id=hSyW5go0v8.

Barnett, S., Kurniawan, S., Thudumu, S., Brannelly, Z. and Abdelrazek, M. (2024) 'Seven failure points when engineering a retrieval augmented generation system', in *Proceedings of the IEEE/ACM 3rd International Conference on AI Engineering – Software Engineering for AI (CAIN 2024)*. New York: ACM, pp. 194–199. doi:10.1145/3644815.3644945.

Es, S., James, J., Espinosa Anke, L. and Schockaert, S. (2024) 'RAGAs: automated evaluation of retrieval augmented generation', in *Proceedings of the 18th Conference of the European Chapter of the Association for Computational Linguistics: System Demonstrations*. Association for Computational Linguistics, pp. 150–158. doi:10.18653/v1/2024.eacl-demo.16.

Hevner, A.R., March, S.T., Park, J. and Ram, S. (2004) 'Design science in information systems research', *MIS Quarterly*, 28(1), pp. 75–105. doi:10.2307/25148625. **Flag:** Crossref gives the pages as 75–106; the paper is usually cited as 75–105. Check against the PDF.

Honovich, O., Aharoni, R., Herzig, J., Taitelbaum, H., Kukliansy, D., Cohen, V., Scialom, T., Szpektor, I., Hassidim, A. and Matias, Y. (2022) 'TRUE: re-evaluating factual consistency evaluation', in *Proceedings of the 2022 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies*. Association for Computational Linguistics, pp. 3905–3920. doi:10.18653/v1/2022.naacl-main.287.

Ji, Z., Lee, N., Frieske, R., Yu, T., Su, D., Xu, Y., Ishii, E., Bang, Y.J., Madotto, A. and Fung, P. (2023) 'Survey of hallucination in natural language generation', *ACM Computing Surveys*, 55(12), pp. 1–38. doi:10.1145/3571730.

Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S. and Kiela, D. (2020) 'Retrieval-augmented generation for knowledge-intensive NLP tasks', in *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*, pp. 9459–9474. Available at: https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html.

Min, S., Krishna, K., Lyu, X., Lewis, M., Yih, W., Koh, P.W., Iyyer, M., Zettlemoyer, L. and Hajishirzi, H. (2023) 'FActScore: fine-grained atomic evaluation of factual precision in long form text generation', in *Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing*. Association for Computational Linguistics, pp. 12076–12100. doi:10.18653/v1/2023.emnlp-main.741.

Peffers, K., Tuunanen, T., Rothenberger, M.A. and Chatterjee, S. (2007) 'A design science research methodology for information systems research', *Journal of Management Information Systems*, 24(3), pp. 45–77. doi:10.2753/MIS0742-1222240302.

Wen, B., Yao, J., Feng, S., Xu, C., Tsvetkov, Y., Howe, B. and Wang, L.L. (2025) 'Know your limits: a survey of abstention in large language models', *Transactions of the Association for Computational Linguistics*, 13, pp. 529–556. doi:10.1162/tacl_a_00754.

Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W. and Yu, D. (2025) 'LongMemEval: benchmarking chat assistants on long-term interactive memory', in *The Thirteenth International Conference on Learning Representations (ICLR 2025)*, poster. Available at: https://openreview.net/forum?id=pZiyCaVuti.

Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D., Xing, E., Zhang, H., Gonzalez, J. and Stoica, I. (2023) 'Judging LLM-as-a-judge with MT-Bench and Chatbot Arena', in *Advances in Neural Information Processing Systems 36 (NeurIPS 2023), Datasets and Benchmarks Track*, pp. 46595–46623. Available at: https://proceedings.neurips.cc/paper_files/paper/2023/hash/91f18a1287b398d378ef22505bf41832-Abstract-Datasets_and_Benchmarks.html.

## Statistical methods used in the analysis

Cohen, J. (1960) 'A coefficient of agreement for nominal scales', *Educational and Psychological Measurement*, 20(1), pp. 37–46. doi:10.1177/001316446002000104. *(Judge validation: Cohen's kappa.)*

Holm, S. (1979) 'A simple sequentially rejective multiple test procedure', *Scandinavian Journal of Statistics*, 6(2), pp. 65–70. **Flag: not verified by tool.** Crossref holds no record (the article has no DOI). Check it by hand at JSTOR (stable ID 4615733). *(Holm correction within each test family.)*

Kerby, D.S. (2014) 'The simple difference formula: an approach to teaching nonparametric correlation', *Comprehensive Psychology*, 3, 11.IT.3.1. doi:10.2466/11.IT.3.1. *(Matched-pairs rank-biserial effect size.)*

McNemar, Q. (1947) 'Note on the sampling error of the difference between correlated proportions or percentages', *Psychometrika*, 12(2), pp. 153–157. doi:10.1007/BF02295996. *(McNemar exact test, binary outcomes with one run.)*

Wilcoxon, F. (1945) 'Individual comparisons by ranking methods', *Biometrics Bulletin*, 1(6), pp. 80–83. doi:10.2307/3001968. **Flag:** Crossref lists only the first page (80); 80–83 is the usual citation. Check against the PDF. *(Wilcoxon signed-rank test on per-scenario means.)*

## Software (versions from `uv.lock`, installed in the project environment)

- Python 3.12.8.
- **Orchestration and storage:** LangGraph 1.2.24 (System B graph, handler `interrupt`); ChromaDB 1.5.9 (vector index).
- **Interface and models:** Streamlit 1.67.0 (handler console); OpenAI Python SDK 3.46.0 (OpenRouter client).
- **Validation:** Pydantic 2.14.3.
- **Analysis and figures:** SciPy 1.18.1 (Wilcoxon), NumPy 2.5.4, pandas 3.1.1, Matplotlib 3.11.2.
- **Models through OpenRouter:**
  - system under test `openai/gpt-oss-120b` (Groq host);
  - generator `qwen/qwen3.8-27b`;
  - judge `anthropic/claude-haiku-5.5`;
  - embeddings `openai/text-embedding-3-small`.

  The access dates and serving hosts are in `results/cost_ledger.csv`.

Software and model citation formats vary between guides. Check the module's referencing guide for how to cite software and online models.
