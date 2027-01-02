# Failure-mechanism decomposition across the four committed corpora (offline)

All numbers recomputed from committed files (`realmt_b2`, `realdoc_2b`, `open_domain`, `neural_closed_qwen3_06b`); no model call, no new data.

## 0. Extraction vs collision bottleneck summary

```json
{
 "rows": [
  {
   "corpus": "template",
   "contract": "cat4@8/16",
   "sentence_tpr": 0.917917,
   "doc_attribution_id_addressed": 1.0,
   "extraction_ceiling_iid": 0.999164,
   "gap_to_ceiling": -0.000836,
   "id_free_false_pair_rate": 0.050476,
   "id_free_false_pair_rate_distinct": 0.005102,
   "verdict": "collision-bound id-free (false-pair rate > 1%); extraction high"
  },
  {
   "corpus": "template",
   "contract": "core6@8/16",
   "sentence_tpr": 0.74,
   "doc_attribution_id_addressed": 0.96,
   "extraction_ceiling_iid": 0.9646,
   "gap_to_ceiling": 0.0046,
   "id_free_false_pair_rate": 0.0,
   "id_free_false_pair_rate_distinct": 0.0,
   "verdict": "neither: extraction high and id-free false rate <= 1%"
  },
  {
   "corpus": "template",
   "contract": "exhaustive6@6/16",
   "sentence_tpr": 0.721042,
   "doc_attribution_id_addressed": 1.0,
   "extraction_ceiling_iid": 0.993563,
   "gap_to_ceiling": -0.006437,
   "id_free_false_pair_rate": 0.0,
   "id_free_false_pair_rate_distinct": 0.0,
   "verdict": "neither: extraction high and id-free false rate <= 1%"
  },
  {
   "corpus": "template",
   "contract": "closed5@6/16",
   "sentence_tpr": 0.7825,
   "doc_attribution_id_addressed": 1.0,
   "extraction_ceiling_iid": 0.998591,
   "gap_to_ceiling": -0.001409,
   "id_free_false_pair_rate": 0.006122,
   "id_free_false_pair_rate_distinct": 0.001633,
   "verdict": "neither: extraction high and id-free false rate <= 1%"
  },
  {
   "corpus": "template",
   "contract": "full9@8/16",
   "sentence_tpr": 0.455417,
   "doc_attribution_id_addressed": 0.43,
   "extraction_ceiling_iid": 0.437299,
   "gap_to_ceiling": 0.007299,
   "id_free_false_pair_rate": 0.0,
   "id_free_false_pair_rate_distinct": 0.0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "wikipedia_translated",
   "contract": "cat4",
   "sentence_tpr": 0.539096,
   "doc_attribution_id_addressed": 0.672872,
   "extraction_ceiling_iid": 0.709347,
   "gap_to_ceiling": 0.036475,
   "id_free_false_pair_rate": 0.781758,
   "verdict": "collision-bound id-free (false-pair rate > 1%); extraction high"
  },
  {
   "corpus": "wikipedia_translated",
   "contract": "cat6",
   "sentence_tpr": 0.464096,
   "doc_attribution_id_addressed": 0.515957,
   "extraction_ceiling_iid": 0.526338,
   "gap_to_ceiling": 0.010381,
   "id_free_false_pair_rate": 0.664807,
   "verdict": "collision-bound id-free (false-pair rate > 1%); extraction high"
  },
  {
   "corpus": "wikipedia_translated",
   "contract": "core6",
   "sentence_tpr": 0.031915,
   "doc_attribution_id_addressed": 0.0,
   "extraction_ceiling_iid": 1e-05,
   "gap_to_ceiling": 1e-05,
   "id_free_false_pair_rate": 0.000546,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "wikipedia_translated",
   "contract": "robust7",
   "sentence_tpr": 0.031915,
   "doc_attribution_id_addressed": 0.0,
   "extraction_ceiling_iid": 1e-05,
   "gap_to_ceiling": 1e-05,
   "id_free_false_pair_rate": 0.000546,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "wikipedia_translated",
   "contract": "full9",
   "sentence_tpr": 0.010106,
   "doc_attribution_id_addressed": 0.0,
   "extraction_ceiling_iid": 0.0,
   "gap_to_ceiling": 0.0,
   "id_free_false_pair_rate": 0.000191,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "open_domain_pooled_text",
   "contract": "cat4",
   "sentence_tpr": 0.745833,
   "doc_attribution_id_addressed": 1.0,
   "id_free_false_pair_rate": 0,
   "verdict": "neither: extraction high and id-free false rate <= 1%"
  },
  {
   "corpus": "open_domain_pooled_text",
   "contract": "cat6",
   "sentence_tpr": 0.620833,
   "doc_attribution_id_addressed": 0.847222,
   "id_free_false_pair_rate": 0,
   "verdict": "neither: extraction high and id-free false rate <= 1%"
  },
  {
   "corpus": "open_domain_pooled_text",
   "contract": "core6",
   "sentence_tpr": 0.375,
   "doc_attribution_id_addressed": 0.333333,
   "id_free_false_pair_rate": 0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "open_domain_pooled_text",
   "contract": "robust7",
   "sentence_tpr": 0.363889,
   "doc_attribution_id_addressed": 0.319444,
   "id_free_false_pair_rate": 0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "open_domain_pooled_text",
   "contract": "full9",
   "sentence_tpr": 0.238889,
   "doc_attribution_id_addressed": 0.180556,
   "id_free_false_pair_rate": 0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "neural_qwen3_0.6b",
   "contract": "cat4",
   "sentence_tpr": 0.186875,
   "doc_attribution_id_addressed": 0.02,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "neural_qwen3_0.6b",
   "contract": "cat6",
   "sentence_tpr": 0.028542,
   "doc_attribution_id_addressed": 0.0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "neural_qwen3_0.6b",
   "contract": "core6",
   "sentence_tpr": 0.0025,
   "doc_attribution_id_addressed": 0.0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "neural_qwen3_0.6b",
   "contract": "robust7",
   "sentence_tpr": 0.001458,
   "doc_attribution_id_addressed": 0.0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  },
  {
   "corpus": "neural_qwen3_0.6b",
   "contract": "full9",
   "sentence_tpr": 0.0,
   "doc_attribution_id_addressed": 0.0,
   "verdict": "extraction-bound (id-addressed doc attribution < 0.5)"
  }
 ]
}
```

## 1. Template (realmt_b2, Stage-2 lexicon)

```json
{
 "n_docs": 50,
 "n_sentences": 800,
 "conditions": [
  "rt",
  "ko",
  "hi",
  "zh",
  "ar",
  "de"
 ],
 "per_field": {
  "agent": {
   "k": 4426,
   "n": 4800,
   "rate": 0.922083,
   "lo": 0.914159,
   "hi": 0.929333,
   "abstention": 374,
   "misread": 0,
   "abstention_share_of_failures": 1.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 666,
      "n": 800,
      "rate": 0.8325,
      "lo": 0.805048,
      "hi": 0.856774
     },
     "abstention": 134,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ko": {
     "correct": {
      "k": 658,
      "n": 800,
      "rate": 0.8225,
      "lo": 0.7945,
      "hi": 0.847417
     },
     "abstention": 142,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "hi": {
     "correct": {
      "k": 786,
      "n": 800,
      "rate": 0.9825,
      "lo": 0.970841,
      "hi": 0.989547
     },
     "abstention": 14,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "zh": {
     "correct": {
      "k": 717,
      "n": 800,
      "rate": 0.89625,
      "lo": 0.873191,
      "hi": 0.915521
     },
     "abstention": 83,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ar": {
     "correct": {
      "k": 799,
      "n": 800,
      "rate": 0.99875,
      "lo": 0.992954,
      "hi": 0.999779
     },
     "abstention": 1,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "de": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    }
   }
  },
  "patient": {
   "k": 3967,
   "n": 4800,
   "rate": 0.826458,
   "lo": 0.815485,
   "hi": 0.83691,
   "abstention": 833,
   "misread": 0,
   "abstention_share_of_failures": 1.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 682,
      "n": 800,
      "rate": 0.8525,
      "lo": 0.826244,
      "hi": 0.875387
     },
     "abstention": 118,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ko": {
     "correct": {
      "k": 762,
      "n": 800,
      "rate": 0.9525,
      "lo": 0.935475,
      "hi": 0.9652
     },
     "abstention": 38,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "hi": {
     "correct": {
      "k": 660,
      "n": 800,
      "rate": 0.825,
      "lo": 0.797134,
      "hi": 0.84976
     },
     "abstention": 140,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "zh": {
     "correct": {
      "k": 738,
      "n": 800,
      "rate": 0.9225,
      "lo": 0.901887,
      "hi": 0.939075
     },
     "abstention": 62,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ar": {
     "correct": {
      "k": 326,
      "n": 800,
      "rate": 0.4075,
      "lo": 0.373971,
      "hi": 0.441913
     },
     "abstention": 474,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "de": {
     "correct": {
      "k": 799,
      "n": 800,
      "rate": 0.99875,
      "lo": 0.992954,
      "hi": 0.999779
     },
     "abstention": 1,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    }
   }
  },
  "predicate": {
   "k": 4184,
   "n": 4800,
   "rate": 0.871667,
   "lo": 0.861907,
   "hi": 0.880832,
   "abstention": 616,
   "misread": 0,
   "abstention_share_of_failures": 1.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 742,
      "n": 800,
      "rate": 0.9275,
      "lo": 0.907415,
      "hi": 0.943499
     },
     "abstention": 58,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ko": {
     "correct": {
      "k": 684,
      "n": 800,
      "rate": 0.855,
      "lo": 0.828904,
      "hi": 0.877703
     },
     "abstention": 116,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "hi": {
     "correct": {
      "k": 760,
      "n": 800,
      "rate": 0.95,
      "lo": 0.93263,
      "hi": 0.963069
     },
     "abstention": 40,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "zh": {
     "correct": {
      "k": 679,
      "n": 800,
      "rate": 0.84875,
      "lo": 0.822259,
      "hi": 0.871908
     },
     "abstention": 121,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ar": {
     "correct": {
      "k": 634,
      "n": 800,
      "rate": 0.7925,
      "lo": 0.763034,
      "hi": 0.81917
     },
     "abstention": 166,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "de": {
     "correct": {
      "k": 685,
      "n": 800,
      "rate": 0.85625,
      "lo": 0.830235,
      "hi": 0.87886
     },
     "abstention": 115,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    }
   }
  },
  "polarity": {
   "k": 4776,
   "n": 4800,
   "rate": 0.995,
   "lo": 0.992571,
   "hi": 0.996638,
   "abstention": 0,
   "misread": 24,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 783,
      "n": 800,
      "rate": 0.97875,
      "lo": 0.966233,
      "hi": 0.986691
     },
     "abstention": 0,
     "misread": 17,
     "abstention_share_of_failures": 0.0
    },
    "ko": {
     "correct": {
      "k": 793,
      "n": 800,
      "rate": 0.99125,
      "lo": 0.98205,
      "hi": 0.995755
     },
     "abstention": 0,
     "misread": 7,
     "abstention_share_of_failures": 0.0
    },
    "hi": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "zh": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "ar": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "de": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    }
   }
  },
  "quantity": {
   "k": 4684,
   "n": 4800,
   "rate": 0.975833,
   "lo": 0.971094,
   "hi": 0.979812,
   "abstention": 0,
   "misread": 116,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "ko": {
     "correct": {
      "k": 781,
      "n": 800,
      "rate": 0.97625,
      "lo": 0.963205,
      "hi": 0.984744
     },
     "abstention": 0,
     "misread": 19,
     "abstention_share_of_failures": 0.0
    },
    "hi": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "zh": {
     "correct": {
      "k": 797,
      "n": 800,
      "rate": 0.99625,
      "lo": 0.989033,
      "hi": 0.998724
     },
     "abstention": 0,
     "misread": 3,
     "abstention_share_of_failures": 0.0
    },
    "ar": {
     "correct": {
      "k": 715,
      "n": 800,
      "rate": 0.89375,
      "lo": 0.870483,
      "hi": 0.913254
     },
     "abstention": 0,
     "misread": 85,
     "abstention_share_of_failures": 0.0
    },
    "de": {
     "correct": {
      "k": 791,
      "n": 800,
      "rate": 0.98875,
      "lo": 0.978758,
      "hi": 0.99407
     },
     "abstention": 0,
     "misread": 9,
     "abstention_share_of_failures": 0.0
    }
   }
  },
  "time_dir": {
   "k": 4662,
   "n": 4800,
   "rate": 0.97125,
   "lo": 0.966133,
   "hi": 0.975614,
   "abstention": 138,
   "misread": 0,
   "abstention_share_of_failures": 1.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 774,
      "n": 800,
      "rate": 0.9675,
      "lo": 0.952806,
      "hi": 0.977726
     },
     "abstention": 26,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ko": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "hi": {
     "correct": {
      "k": 773,
      "n": 800,
      "rate": 0.96625,
      "lo": 0.951341,
      "hi": 0.976703
     },
     "abstention": 27,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "zh": {
     "correct": {
      "k": 716,
      "n": 800,
      "rate": 0.895,
      "lo": 0.871837,
      "hi": 0.914388
     },
     "abstention": 84,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    },
    "ar": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "de": {
     "correct": {
      "k": 799,
      "n": 800,
      "rate": 0.99875,
      "lo": 0.992954,
      "hi": 0.999779
     },
     "abstention": 1,
     "misread": 0,
     "abstention_share_of_failures": 1.0
    }
   }
  },
  "modality": {
   "k": 4142,
   "n": 4800,
   "rate": 0.862917,
   "lo": 0.852896,
   "hi": 0.872357,
   "abstention": 0,
   "misread": 658,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 638,
      "n": 800,
      "rate": 0.7975,
      "lo": 0.768261,
      "hi": 0.823895
     },
     "abstention": 0,
     "misread": 162,
     "abstention_share_of_failures": 0.0
    },
    "ko": {
     "correct": {
      "k": 656,
      "n": 800,
      "rate": 0.82,
      "lo": 0.791868,
      "hi": 0.845073
     },
     "abstention": 0,
     "misread": 144,
     "abstention_share_of_failures": 0.0
    },
    "hi": {
     "correct": {
      "k": 792,
      "n": 800,
      "rate": 0.99,
      "lo": 0.980392,
      "hi": 0.994924
     },
     "abstention": 0,
     "misread": 8,
     "abstention_share_of_failures": 0.0
    },
    "zh": {
     "correct": {
      "k": 652,
      "n": 800,
      "rate": 0.815,
      "lo": 0.78661,
      "hi": 0.84038
     },
     "abstention": 0,
     "misread": 148,
     "abstention_share_of_failures": 0.0
    },
    "ar": {
     "correct": {
      "k": 796,
      "n": 800,
      "rate": 0.995,
      "lo": 0.987215,
      "hi": 0.998054
     },
     "abstention": 0,
     "misread": 4,
     "abstention_share_of_failures": 0.0
    },
    "de": {
     "correct": {
      "k": 608,
      "n": 800,
      "rate": 0.76,
      "lo": 0.729207,
      "hi": 0.788308
     },
     "abstention": 0,
     "misread": 192,
     "abstention_share_of_failures": 0.0
    }
   }
  },
  "attribution": {
   "k": 4669,
   "n": 4800,
   "rate": 0.972708,
   "lo": 0.967707,
   "hi": 0.976953,
   "abstention": 0,
   "misread": 131,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 788,
      "n": 800,
      "rate": 0.985,
      "lo": 0.973966,
      "hi": 0.991399
     },
     "abstention": 0,
     "misread": 12,
     "abstention_share_of_failures": 0.0
    },
    "ko": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "hi": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "zh": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    },
    "ar": {
     "correct": {
      "k": 681,
      "n": 800,
      "rate": 0.85125,
      "lo": 0.824915,
      "hi": 0.874228
     },
     "abstention": 0,
     "misread": 119,
     "abstention_share_of_failures": 0.0
    },
    "de": {
     "correct": {
      "k": 800,
      "n": 800,
      "rate": 1.0,
      "lo": 0.995221,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0,
     "abstention_share_of_failures": null
    }
   }
  },
  "causation": {
   "k": 4095,
   "n": 4800,
   "rate": 0.853125,
   "lo": 0.842829,
   "hi": 0.862857,
   "abstention": 0,
   "misread": 705,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "rt": {
     "correct": {
      "k": 560,
      "n": 800,
      "rate": 0.7,
      "lo": 0.667351,
      "hi": 0.730738
     },
     "abstention": 0,
     "misread": 240,
     "abstention_share_of_failures": 0.0
    },
    "ko": {
     "correct": {
      "k": 592,
      "n": 800,
      "rate": 0.74,
      "lo": 0.708509,
      "hi": 0.769197
     },
     "abstention": 0,
     "misread": 208,
     "abstention_share_of_failures": 0.0
    },
    "hi": {
     "correct": {
      "k": 734,
      "n": 800,
      "rate": 0.9175,
      "lo": 0.896381,
      "hi": 0.934628
     },
     "abstention": 0,
     "misread": 66,
     "abstention_share_of_failures": 0.0
    },
    "zh": {
     "correct": {
      "k": 613,
      "n": 800,
      "rate": 0.76625,
      "lo": 0.735693,
      "hi": 0.794262
     },
     "abstention": 0,
     "misread": 187,
     "abstention_share_of_failures": 0.0
    },
    "ar": {
     "correct": {
      "k": 797,
      "n": 800,
      "rate": 0.99625,
      "lo": 0.989033,
      "hi": 0.998724
     },
     "abstention": 0,
     "misread": 3,
     "abstention_share_of_failures": 0.0
    },
    "de": {
     "correct": {
      "k": 799,
      "n": 800,
      "rate": 0.99875,
      "lo": 0.992954,
      "hi": 0.999779
     },
     "abstention": 0,
     "misread": 1,
     "abstention_share_of_failures": 0.0
    }
   }
  }
 },
 "field_class_recovery_pooled": {
  "closed_categorical": 0.9787,
  "modal_relational": 0.858,
  "open_lexical": 0.8734
 },
 "contracts": {
  "cat4@8/16": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution"
   ],
   "threshold_of_16": 8,
   "sentence_tpr_pooled": 0.917917,
   "sentence_tpr_by_condition": {
    "rt": 0.93125,
    "ko": 0.9675,
    "hi": 0.96625,
    "zh": 0.89125,
    "ar": 0.76375,
    "de": 0.9875
   },
   "sentence_tpr_ci": {
    "rt": {
     "k": 745,
     "n": 800,
     "rate": 0.93125,
     "lo": 0.911576,
     "hi": 0.946802
    },
    "ko": {
     "k": 774,
     "n": 800,
     "rate": 0.9675,
     "lo": 0.952806,
     "hi": 0.977726
    },
    "hi": {
     "k": 773,
     "n": 800,
     "rate": 0.96625,
     "lo": 0.951341,
     "hi": 0.976703
    },
    "zh": {
     "k": 713,
     "n": 800,
     "rate": 0.89125,
     "lo": 0.867777,
     "hi": 0.910983
    },
    "ar": {
     "k": 611,
     "n": 800,
     "rate": 0.76375,
     "lo": 0.733098,
     "hi": 0.791881
    },
    "de": {
     "k": 790,
     "n": 800,
     "rate": 0.9875,
     "lo": 0.977144,
     "hi": 0.993196
    }
   },
   "doc_attribution_pooled": 1.0,
   "doc_attribution_by_condition": {
    "rt": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "ko": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "hi": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "zh": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "ar": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "de": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    }
   },
   "extraction_ceiling_iid_doc": 0.999164,
   "doc_gap_to_ceiling": -0.000836,
   "field_rescue": {
    "polarity": {
     "sentence_tpr_gain": 0.005,
     "doc_attribution_gain": 0.0
    },
    "quantity": {
     "sentence_tpr_gain": 0.021042,
     "doc_attribution_gain": 0.0
    },
    "time_dir": {
     "sentence_tpr_gain": 0.02875,
     "doc_attribution_gain": 0.0
    },
    "attribution": {
     "sentence_tpr_gain": 0.024167,
     "doc_attribution_gain": 0.0
    }
   },
   "id_free_pairs": 14700,
   "id_free_false_pairs_sentence_rule": 742,
   "id_free_false_rate_sentence_rule": 0.050476,
   "id_free_false_pairs_distinct_rule": 75,
   "id_free_false_rate_distinct_rule": 0.005102,
   "abstention_share_of_sentence_failures": 0.3374
  },
  "core6@8/16": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent"
   ],
   "threshold_of_16": 8,
   "sentence_tpr_pooled": 0.74,
   "sentence_tpr_by_condition": {
    "rt": 0.72,
    "ko": 0.68375,
    "hi": 0.90125,
    "zh": 0.66625,
    "ar": 0.61875,
    "de": 0.85
   },
   "sentence_tpr_ci": {
    "rt": {
     "k": 576,
     "n": 800,
     "rate": 0.72,
     "lo": 0.687892,
     "hi": 0.750005
    },
    "ko": {
     "k": 547,
     "n": 800,
     "rate": 0.68375,
     "lo": 0.650714,
     "hi": 0.71503
    },
    "hi": {
     "k": 721,
     "n": 800,
     "rate": 0.90125,
     "lo": 0.87862,
     "hi": 0.920045
    },
    "zh": {
     "k": 533,
     "n": 800,
     "rate": 0.66625,
     "lo": 0.632848,
     "hi": 0.698063
    },
    "ar": {
     "k": 495,
     "n": 800,
     "rate": 0.61875,
     "lo": 0.584602,
     "hi": 0.651763
    },
    "de": {
     "k": 680,
     "n": 800,
     "rate": 0.85,
     "lo": 0.823587,
     "hi": 0.873068
    }
   },
   "doc_attribution_pooled": 0.96,
   "doc_attribution_by_condition": {
    "rt": {
     "k": 49,
     "n": 50,
     "rate": 0.98,
     "lo": 0.895046,
     "hi": 0.996461
    },
    "ko": {
     "k": 47,
     "n": 50,
     "rate": 0.94,
     "lo": 0.837829,
     "hi": 0.979385
    },
    "hi": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "zh": {
     "k": 47,
     "n": 50,
     "rate": 0.94,
     "lo": 0.837829,
     "hi": 0.979385
    },
    "ar": {
     "k": 45,
     "n": 50,
     "rate": 0.9,
     "lo": 0.786398,
     "hi": 0.956524
    },
    "de": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    }
   },
   "extraction_ceiling_iid_doc": 0.9646,
   "doc_gap_to_ceiling": 0.0046,
   "field_rescue": {
    "polarity": {
     "sentence_tpr_gain": 0.002708,
     "doc_attribution_gain": 0.003333
    },
    "quantity": {
     "sentence_tpr_gain": 0.016042,
     "doc_attribution_gain": 0.01
    },
    "time_dir": {
     "sentence_tpr_gain": 0.026458,
     "doc_attribution_gain": 0.013333
    },
    "attribution": {
     "sentence_tpr_gain": 0.01625,
     "doc_attribution_gain": 0.013333
    },
    "predicate": {
     "sentence_tpr_gain": 0.103542,
     "doc_attribution_gain": 0.04
    },
    "agent": {
     "sentence_tpr_gain": 0.065833,
     "doc_attribution_gain": 0.023333
    }
   },
   "id_free_pairs": 14700,
   "id_free_false_pairs_sentence_rule": 0,
   "id_free_false_rate_sentence_rule": 0.0,
   "id_free_false_pairs_distinct_rule": 0,
   "id_free_false_rate_distinct_rule": 0.0,
   "abstention_share_of_sentence_failures": 0.8063
  },
  "exhaustive6@6/16": {
   "fields": [
    "agent",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution"
   ],
   "threshold_of_16": 6,
   "sentence_tpr_pooled": 0.721042,
   "sentence_tpr_by_condition": {
    "rt": 0.59875,
    "ko": 0.63125,
    "hi": 0.94125,
    "zh": 0.635,
    "ar": 0.76,
    "de": 0.76
   },
   "sentence_tpr_ci": {
    "rt": {
     "k": 479,
     "n": 800,
     "rate": 0.59875,
     "lo": 0.564391,
     "hi": 0.632165
    },
    "ko": {
     "k": 505,
     "n": 800,
     "rate": 0.63125,
     "lo": 0.597264,
     "hi": 0.663981
    },
    "hi": {
     "k": 753,
     "n": 800,
     "rate": 0.94125,
     "lo": 0.922749,
     "hi": 0.955534
    },
    "zh": {
     "k": 508,
     "n": 800,
     "rate": 0.635,
     "lo": 0.601068,
     "hi": 0.667642
    },
    "ar": {
     "k": 608,
     "n": 800,
     "rate": 0.76,
     "lo": 0.729207,
     "hi": 0.788308
    },
    "de": {
     "k": 608,
     "n": 800,
     "rate": 0.76,
     "lo": 0.729207,
     "hi": 0.788308
    }
   },
   "doc_attribution_pooled": 1.0,
   "doc_attribution_by_condition": {
    "rt": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "ko": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "hi": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "zh": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "ar": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "de": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    }
   },
   "extraction_ceiling_iid_doc": 0.993563,
   "doc_gap_to_ceiling": -0.006437,
   "field_rescue": {
    "agent": {
     "sentence_tpr_gain": 0.068542,
     "doc_attribution_gain": 0.0
    },
    "polarity": {
     "sentence_tpr_gain": 0.0025,
     "doc_attribution_gain": 0.0
    },
    "quantity": {
     "sentence_tpr_gain": 0.017292,
     "doc_attribution_gain": 0.0
    },
    "time_dir": {
     "sentence_tpr_gain": 0.02375,
     "doc_attribution_gain": 0.0
    },
    "modality": {
     "sentence_tpr_gain": 0.1225,
     "doc_attribution_gain": 0.0
    },
    "attribution": {
     "sentence_tpr_gain": 0.023333,
     "doc_attribution_gain": 0.0
    }
   },
   "id_free_pairs": 14700,
   "id_free_false_pairs_sentence_rule": 0,
   "id_free_false_rate_sentence_rule": 0.0,
   "id_free_false_pairs_distinct_rule": 0,
   "id_free_false_rate_distinct_rule": 0.0,
   "abstention_share_of_sentence_failures": 0.3553
  },
  "closed5@6/16": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "causation"
   ],
   "threshold_of_16": 6,
   "sentence_tpr_pooled": 0.7825,
   "sentence_tpr_by_condition": {
    "rt": 0.67625,
    "ko": 0.71625,
    "hi": 0.8875,
    "zh": 0.665,
    "ar": 0.7625,
    "de": 0.9875
   },
   "sentence_tpr_ci": {
    "rt": {
     "k": 541,
     "n": 800,
     "rate": 0.67625,
     "lo": 0.643051,
     "hi": 0.707765
    },
    "ko": {
     "k": 573,
     "n": 800,
     "rate": 0.71625,
     "lo": 0.684035,
     "hi": 0.746398
    },
    "hi": {
     "k": 710,
     "n": 800,
     "rate": 0.8875,
     "lo": 0.863726,
     "hi": 0.90757
    },
    "zh": {
     "k": 532,
     "n": 800,
     "rate": 0.665,
     "lo": 0.631574,
     "hi": 0.696849
    },
    "ar": {
     "k": 610,
     "n": 800,
     "rate": 0.7625,
     "lo": 0.731801,
     "hi": 0.79069
    },
    "de": {
     "k": 790,
     "n": 800,
     "rate": 0.9875,
     "lo": 0.977144,
     "hi": 0.993196
    }
   },
   "doc_attribution_pooled": 1.0,
   "doc_attribution_by_condition": {
    "rt": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "ko": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "hi": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "zh": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "ar": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    },
    "de": {
     "k": 50,
     "n": 50,
     "rate": 1.0,
     "lo": 0.928652,
     "hi": 1.0
    }
   },
   "extraction_ceiling_iid_doc": 0.998591,
   "doc_gap_to_ceiling": -0.001409,
   "field_rescue": {
    "polarity": {
     "sentence_tpr_gain": 0.000417,
     "doc_attribution_gain": 0.0
    },
    "quantity": {
     "sentence_tpr_gain": 0.021042,
     "doc_attribution_gain": 0.0
    },
    "time_dir": {
     "sentence_tpr_gain": 0.023125,
     "doc_attribution_gain": 0.0
    },
    "attribution": {
     "sentence_tpr_gain": 0.022917,
     "doc_attribution_gain": 0.0
    },
    "causation": {
     "sentence_tpr_gain": 0.135417,
     "doc_attribution_gain": 0.0
    }
   },
   "id_free_pairs": 14700,
   "id_free_false_pairs_sentence_rule": 90,
   "id_free_false_rate_sentence_rule": 0.006122,
   "id_free_false_pairs_distinct_rule": 24,
   "id_free_false_rate_distinct_rule": 0.001633,
   "abstention_share_of_sentence_failures": 0.1239
  },
  "full9@8/16": {
   "fields": [
    "agent",
    "patient",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "threshold_of_16": 8,
   "sentence_tpr_pooled": 0.455417,
   "sentence_tpr_by_condition": {
    "rt": 0.3825,
    "ko": 0.41625,
    "hi": 0.69375,
    "zh": 0.325,
    "ar": 0.25625,
    "de": 0.65875
   },
   "sentence_tpr_ci": {
    "rt": {
     "k": 306,
     "n": 800,
     "rate": 0.3825,
     "lo": 0.34946,
     "hi": 0.416663
    },
    "ko": {
     "k": 333,
     "n": 800,
     "rate": 0.41625,
     "lo": 0.382571,
     "hi": 0.450729
    },
    "hi": {
     "k": 555,
     "n": 800,
     "rate": 0.69375,
     "lo": 0.660946,
     "hi": 0.724702
    },
    "zh": {
     "k": 260,
     "n": 800,
     "rate": 0.325,
     "lo": 0.293447,
     "hi": 0.358226
    },
    "ar": {
     "k": 205,
     "n": 800,
     "rate": 0.25625,
     "lo": 0.227213,
     "hi": 0.287617
    },
    "de": {
     "k": 527,
     "n": 800,
     "rate": 0.65875,
     "lo": 0.625206,
     "hi": 0.690776
    }
   },
   "doc_attribution_pooled": 0.43,
   "doc_attribution_by_condition": {
    "rt": {
     "k": 14,
     "n": 50,
     "rate": 0.28,
     "lo": 0.174742,
     "hi": 0.416651
    },
    "ko": {
     "k": 16,
     "n": 50,
     "rate": 0.32,
     "lo": 0.207582,
     "hi": 0.458103
    },
    "hi": {
     "k": 47,
     "n": 50,
     "rate": 0.94,
     "lo": 0.837829,
     "hi": 0.979385
    },
    "zh": {
     "k": 4,
     "n": 50,
     "rate": 0.08,
     "lo": 0.03155,
     "hi": 0.188382
    },
    "ar": {
     "k": 1,
     "n": 50,
     "rate": 0.02,
     "lo": 0.003539,
     "hi": 0.104954
    },
    "de": {
     "k": 47,
     "n": 50,
     "rate": 0.94,
     "lo": 0.837829,
     "hi": 0.979385
    }
   },
   "extraction_ceiling_iid_doc": 0.437299,
   "doc_gap_to_ceiling": 0.007299,
   "field_rescue": {
    "agent": {
     "sentence_tpr_gain": 0.054583,
     "doc_attribution_gain": 0.176667
    },
    "patient": {
     "sentence_tpr_gain": 0.090833,
     "doc_attribution_gain": 0.18
    },
    "predicate": {
     "sentence_tpr_gain": 0.051458,
     "doc_attribution_gain": 0.086667
    },
    "polarity": {
     "sentence_tpr_gain": 0.0,
     "doc_attribution_gain": 0.0
    },
    "quantity": {
     "sentence_tpr_gain": 0.009792,
     "doc_attribution_gain": 0.03
    },
    "time_dir": {
     "sentence_tpr_gain": 0.015208,
     "doc_attribution_gain": 0.04
    },
    "modality": {
     "sentence_tpr_gain": 0.078333,
     "doc_attribution_gain": 0.163333
    },
    "attribution": {
     "sentence_tpr_gain": 0.008958,
     "doc_attribution_gain": 0.013333
    },
    "causation": {
     "sentence_tpr_gain": 0.074583,
     "doc_attribution_gain": 0.21
    }
   },
   "id_free_pairs": 14700,
   "id_free_false_pairs_sentence_rule": 0,
   "id_free_false_rate_sentence_rule": 0.0,
   "id_free_false_pairs_distinct_rule": 0,
   "id_free_false_rate_distinct_rule": 0.0,
   "abstention_share_of_sentence_failures": 0.5455
  }
 },
 "verification": {
  "cat4_sentence_tpr_committed_0.918": {
   "computed": 0.917917,
   "committed": 0.917917,
   "matches": true
  },
  "cat4_doc_committed_1.000": {
   "computed": 1.0,
   "committed": 1.0,
   "matches": true
  },
  "core6_sentence_tpr_committed_0.740": {
   "computed": 0.74,
   "committed": 0.74,
   "matches": true
  },
  "core6_doc_committed_0.960": {
   "computed": 0.96,
   "committed": 0.96,
   "matches": true
  },
  "cat4_idfree_committed_742_of_14700": {
   "computed": 742,
   "committed": 742,
   "matches": true
  },
  "core6_idfree_committed_0_of_14700": {
   "computed": 0,
   "committed": 0,
   "matches": true
  }
 },
 "abstention_share_by_field": {
  "agent": 1.0,
  "patient": 1.0,
  "predicate": 1.0,
  "polarity": 0.0,
  "quantity": 0.0,
  "time_dir": 1.0,
  "modality": 0.0,
  "attribution": 0.0,
  "causation": 0.0
 }
}
```

## 2. Wikipedia (realdoc_2b, X1' Qwen2.5-3B)

```json
{
 "n_docs": 120,
 "n_sentences": 1200,
 "conditions": [
  "clean",
  "para",
  "t1_ko",
  "t1_zh",
  "t1_de",
  "t1_ar"
 ],
 "per_field_clean": {
  "agent": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "patient": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "predicate": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "polarity": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "quantity": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "time_dir": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "modality": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "attribution": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  },
  "causation": {
   "k": 1200,
   "n": 1200,
   "rate": 1.0,
   "lo": 0.996809,
   "hi": 1.0,
   "abstention": 0,
   "misread": 0,
   "abstention_share_of_failures": null,
   "by_condition": {
    "clean": {
     "correct": {
      "k": 1200,
      "n": 1200,
      "rate": 1.0,
      "lo": 0.996809,
      "hi": 1.0
     },
     "abstention": 0,
     "misread": 0
    }
   }
  }
 },
 "per_field_para": {
  "agent": {
   "k": 611,
   "n": 1200,
   "rate": 0.509167,
   "lo": 0.480898,
   "hi": 0.537377,
   "abstention": 81,
   "misread": 508,
   "abstention_share_of_failures": 0.137521,
   "by_condition": {
    "para": {
     "correct": {
      "k": 611,
      "n": 1200,
      "rate": 0.509167,
      "lo": 0.480898,
      "hi": 0.537377
     },
     "abstention": 81,
     "misread": 508
    }
   }
  },
  "patient": {
   "k": 333,
   "n": 1200,
   "rate": 0.2775,
   "lo": 0.252906,
   "hi": 0.303514,
   "abstention": 49,
   "misread": 818,
   "abstention_share_of_failures": 0.056517,
   "by_condition": {
    "para": {
     "correct": {
      "k": 333,
      "n": 1200,
      "rate": 0.2775,
      "lo": 0.252906,
      "hi": 0.303514
     },
     "abstention": 49,
     "misread": 818
    }
   }
  },
  "predicate": {
   "k": 68,
   "n": 1200,
   "rate": 0.056667,
   "lo": 0.044944,
   "hi": 0.071218,
   "abstention": 4,
   "misread": 1128,
   "abstention_share_of_failures": 0.003534,
   "by_condition": {
    "para": {
     "correct": {
      "k": 68,
      "n": 1200,
      "rate": 0.056667,
      "lo": 0.044944,
      "hi": 0.071218
     },
     "abstention": 4,
     "misread": 1128
    }
   }
  },
  "polarity": {
   "k": 1138,
   "n": 1200,
   "rate": 0.948333,
   "lo": 0.934317,
   "hi": 0.959488,
   "abstention": 1,
   "misread": 61,
   "abstention_share_of_failures": 0.016129,
   "by_condition": {
    "para": {
     "correct": {
      "k": 1138,
      "n": 1200,
      "rate": 0.948333,
      "lo": 0.934317,
      "hi": 0.959488
     },
     "abstention": 1,
     "misread": 61
    }
   }
  },
  "quantity": {
   "k": 961,
   "n": 1200,
   "rate": 0.800833,
   "lo": 0.777293,
   "hi": 0.822454,
   "abstention": 70,
   "misread": 169,
   "abstention_share_of_failures": 0.292887,
   "by_condition": {
    "para": {
     "correct": {
      "k": 961,
      "n": 1200,
      "rate": 0.800833,
      "lo": 0.777293,
      "hi": 0.822454
     },
     "abstention": 70,
     "misread": 169
    }
   }
  },
  "time_dir": {
   "k": 927,
   "n": 1200,
   "rate": 0.7725,
   "lo": 0.747933,
   "hi": 0.795328,
   "abstention": 1,
   "misread": 272,
   "abstention_share_of_failures": 0.003663,
   "by_condition": {
    "para": {
     "correct": {
      "k": 927,
      "n": 1200,
      "rate": 0.7725,
      "lo": 0.747933,
      "hi": 0.795328
     },
     "abstention": 1,
     "misread": 272
    }
   }
  },
  "modality": {
   "k": 1196,
   "n": 1200,
   "rate": 0.996667,
   "lo": 0.991461,
   "hi": 0.998703,
   "abstention": 0,
   "misread": 4,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "para": {
     "correct": {
      "k": 1196,
      "n": 1200,
      "rate": 0.996667,
      "lo": 0.991461,
      "hi": 0.998703
     },
     "abstention": 0,
     "misread": 4
    }
   }
  },
  "attribution": {
   "k": 1162,
   "n": 1200,
   "rate": 0.968333,
   "lo": 0.956835,
   "hi": 0.976843,
   "abstention": 1,
   "misread": 37,
   "abstention_share_of_failures": 0.026316,
   "by_condition": {
    "para": {
     "correct": {
      "k": 1162,
      "n": 1200,
      "rate": 0.968333,
      "lo": 0.956835,
      "hi": 0.976843
     },
     "abstention": 1,
     "misread": 37
    }
   }
  },
  "causation": {
   "k": 1067,
   "n": 1200,
   "rate": 0.889167,
   "lo": 0.870148,
   "hi": 0.905702,
   "abstention": 1,
   "misread": 132,
   "abstention_share_of_failures": 0.007519,
   "by_condition": {
    "para": {
     "correct": {
      "k": 1067,
      "n": 1200,
      "rate": 0.889167,
      "lo": 0.870148,
      "hi": 0.905702
     },
     "abstention": 1,
     "misread": 132
    }
   }
  }
 },
 "per_field_translated": {
  "agent": {
   "k": 1141,
   "n": 3760,
   "rate": 0.303457,
   "lo": 0.288969,
   "hi": 0.318347,
   "abstention": 1288,
   "misread": 1331,
   "abstention_share_of_failures": 0.491791,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 258,
      "n": 900,
      "rate": 0.286667,
      "lo": 0.258079,
      "hi": 0.317068
     },
     "abstention": 368,
     "misread": 274
    },
    "t1_zh": {
     "correct": {
      "k": 309,
      "n": 1010,
      "rate": 0.305941,
      "lo": 0.278302,
      "hi": 0.33505
     },
     "abstention": 528,
     "misread": 173
    },
    "t1_de": {
     "correct": {
      "k": 383,
      "n": 1100,
      "rate": 0.348182,
      "lo": 0.320602,
      "hi": 0.376819
     },
     "abstention": 139,
     "misread": 578
    },
    "t1_ar": {
     "correct": {
      "k": 191,
      "n": 750,
      "rate": 0.254667,
      "lo": 0.224791,
      "hi": 0.287043
     },
     "abstention": 253,
     "misread": 306
    }
   }
  },
  "patient": {
   "k": 493,
   "n": 3760,
   "rate": 0.131117,
   "lo": 0.120704,
   "hi": 0.142283,
   "abstention": 1531,
   "misread": 1736,
   "abstention_share_of_failures": 0.468626,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 110,
      "n": 900,
      "rate": 0.122222,
      "lo": 0.102414,
      "hi": 0.145242
     },
     "abstention": 471,
     "misread": 319
    },
    "t1_zh": {
     "correct": {
      "k": 116,
      "n": 1010,
      "rate": 0.114851,
      "lo": 0.09663,
      "hi": 0.135991
     },
     "abstention": 670,
     "misread": 224
    },
    "t1_de": {
     "correct": {
      "k": 176,
      "n": 1100,
      "rate": 0.16,
      "lo": 0.139524,
      "hi": 0.182842
     },
     "abstention": 71,
     "misread": 853
    },
    "t1_ar": {
     "correct": {
      "k": 91,
      "n": 750,
      "rate": 0.121333,
      "lo": 0.099875,
      "hi": 0.146651
     },
     "abstention": 319,
     "misread": 340
    }
   }
  },
  "predicate": {
   "k": 522,
   "n": 3760,
   "rate": 0.13883,
   "lo": 0.128146,
   "hi": 0.150251,
   "abstention": 808,
   "misread": 2430,
   "abstention_share_of_failures": 0.249537,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 137,
      "n": 900,
      "rate": 0.152222,
      "lo": 0.130234,
      "hi": 0.177167
     },
     "abstention": 228,
     "misread": 535
    },
    "t1_zh": {
     "correct": {
      "k": 141,
      "n": 1010,
      "rate": 0.139604,
      "lo": 0.119592,
      "hi": 0.162347
     },
     "abstention": 397,
     "misread": 472
    },
    "t1_de": {
     "correct": {
      "k": 128,
      "n": 1100,
      "rate": 0.116364,
      "lo": 0.098735,
      "hi": 0.136662
     },
     "abstention": 10,
     "misread": 962
    },
    "t1_ar": {
     "correct": {
      "k": 116,
      "n": 750,
      "rate": 0.154667,
      "lo": 0.130555,
      "hi": 0.182298
     },
     "abstention": 173,
     "misread": 461
    }
   }
  },
  "polarity": {
   "k": 3481,
   "n": 3760,
   "rate": 0.925798,
   "lo": 0.916979,
   "hi": 0.933748,
   "abstention": 0,
   "misread": 279,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 836,
      "n": 900,
      "rate": 0.928889,
      "lo": 0.910212,
      "hi": 0.94392
     },
     "abstention": 0,
     "misread": 64
    },
    "t1_zh": {
     "correct": {
      "k": 935,
      "n": 1010,
      "rate": 0.925743,
      "lo": 0.90791,
      "hi": 0.940349
     },
     "abstention": 0,
     "misread": 75
    },
    "t1_de": {
     "correct": {
      "k": 1021,
      "n": 1100,
      "rate": 0.928182,
      "lo": 0.911388,
      "hi": 0.941995
     },
     "abstention": 0,
     "misread": 79
    },
    "t1_ar": {
     "correct": {
      "k": 689,
      "n": 750,
      "rate": 0.918667,
      "lo": 0.896904,
      "hi": 0.936162
     },
     "abstention": 0,
     "misread": 61
    }
   }
  },
  "quantity": {
   "k": 2959,
   "n": 3760,
   "rate": 0.786968,
   "lo": 0.773591,
   "hi": 0.799759,
   "abstention": 253,
   "misread": 548,
   "abstention_share_of_failures": 0.315855,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 685,
      "n": 900,
      "rate": 0.761111,
      "lo": 0.732181,
      "hi": 0.787822
     },
     "abstention": 65,
     "misread": 150
    },
    "t1_zh": {
     "correct": {
      "k": 817,
      "n": 1010,
      "rate": 0.808911,
      "lo": 0.783511,
      "hi": 0.83197
     },
     "abstention": 68,
     "misread": 125
    },
    "t1_de": {
     "correct": {
      "k": 873,
      "n": 1100,
      "rate": 0.793636,
      "lo": 0.768719,
      "hi": 0.81651
     },
     "abstention": 64,
     "misread": 163
    },
    "t1_ar": {
     "correct": {
      "k": 584,
      "n": 750,
      "rate": 0.778667,
      "lo": 0.747577,
      "hi": 0.806916
     },
     "abstention": 56,
     "misread": 110
    }
   }
  },
  "time_dir": {
   "k": 2822,
   "n": 3760,
   "rate": 0.750532,
   "lo": 0.73645,
   "hi": 0.764102,
   "abstention": 0,
   "misread": 938,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 656,
      "n": 900,
      "rate": 0.728889,
      "lo": 0.698919,
      "hi": 0.756913
     },
     "abstention": 0,
     "misread": 244
    },
    "t1_zh": {
     "correct": {
      "k": 777,
      "n": 1010,
      "rate": 0.769307,
      "lo": 0.742335,
      "hi": 0.794238
     },
     "abstention": 0,
     "misread": 233
    },
    "t1_de": {
     "correct": {
      "k": 825,
      "n": 1100,
      "rate": 0.75,
      "lo": 0.723571,
      "hi": 0.774689
     },
     "abstention": 0,
     "misread": 275
    },
    "t1_ar": {
     "correct": {
      "k": 564,
      "n": 750,
      "rate": 0.752,
      "lo": 0.719861,
      "hi": 0.78157
     },
     "abstention": 0,
     "misread": 186
    }
   }
  },
  "modality": {
   "k": 3751,
   "n": 3760,
   "rate": 0.997606,
   "lo": 0.995457,
   "hi": 0.99874,
   "abstention": 0,
   "misread": 9,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 898,
      "n": 900,
      "rate": 0.997778,
      "lo": 0.991934,
      "hi": 0.99939
     },
     "abstention": 0,
     "misread": 2
    },
    "t1_zh": {
     "correct": {
      "k": 1007,
      "n": 1010,
      "rate": 0.99703,
      "lo": 0.991304,
      "hi": 0.998989
     },
     "abstention": 0,
     "misread": 3
    },
    "t1_de": {
     "correct": {
      "k": 1098,
      "n": 1100,
      "rate": 0.998182,
      "lo": 0.993395,
      "hi": 0.999501
     },
     "abstention": 0,
     "misread": 2
    },
    "t1_ar": {
     "correct": {
      "k": 748,
      "n": 750,
      "rate": 0.997333,
      "lo": 0.99033,
      "hi": 0.999268
     },
     "abstention": 0,
     "misread": 2
    }
   }
  },
  "attribution": {
   "k": 3602,
   "n": 3760,
   "rate": 0.957979,
   "lo": 0.951084,
   "hi": 0.963938,
   "abstention": 0,
   "misread": 158,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 861,
      "n": 900,
      "rate": 0.956667,
      "lo": 0.941311,
      "hi": 0.968141
     },
     "abstention": 0,
     "misread": 39
    },
    "t1_zh": {
     "correct": {
      "k": 971,
      "n": 1010,
      "rate": 0.961386,
      "lo": 0.94765,
      "hi": 0.971626
     },
     "abstention": 0,
     "misread": 39
    },
    "t1_de": {
     "correct": {
      "k": 1058,
      "n": 1100,
      "rate": 0.961818,
      "lo": 0.948792,
      "hi": 0.97163
     },
     "abstention": 0,
     "misread": 42
    },
    "t1_ar": {
     "correct": {
      "k": 712,
      "n": 750,
      "rate": 0.949333,
      "lo": 0.931221,
      "hi": 0.962866
     },
     "abstention": 0,
     "misread": 38
    }
   }
  },
  "causation": {
   "k": 3153,
   "n": 3760,
   "rate": 0.838564,
   "lo": 0.826459,
   "hi": 0.849978,
   "abstention": 0,
   "misread": 607,
   "abstention_share_of_failures": 0.0,
   "by_condition": {
    "t1_ko": {
     "correct": {
      "k": 735,
      "n": 900,
      "rate": 0.816667,
      "lo": 0.790059,
      "hi": 0.840582
     },
     "abstention": 0,
     "misread": 165
    },
    "t1_zh": {
     "correct": {
      "k": 853,
      "n": 1010,
      "rate": 0.844554,
      "lo": 0.820908,
      "hi": 0.86559
     },
     "abstention": 0,
     "misread": 157
    },
    "t1_de": {
     "correct": {
      "k": 921,
      "n": 1100,
      "rate": 0.837273,
      "lo": 0.814292,
      "hi": 0.857906
     },
     "abstention": 0,
     "misread": 179
    },
    "t1_ar": {
     "correct": {
      "k": 644,
      "n": 750,
      "rate": 0.858667,
      "lo": 0.831904,
      "hi": 0.881774
     },
     "abstention": 0,
     "misread": 106
    }
   }
  }
 },
 "field_class_recovery": {
  "clean": {
   "closed_categorical": 1.0,
   "modal_relational": 1.0,
   "open_lexical": 1.0
  },
  "para": {
   "closed_categorical": 0.8725,
   "modal_relational": 0.9429,
   "open_lexical": 0.2811
  },
  "translated": {
   "closed_categorical": 0.8553,
   "modal_relational": 0.9181,
   "open_lexical": 0.1911
  }
 },
 "contracts": {
  "cat4": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution"
   ],
   "sentence_tpr_clean": {
    "k": 1200,
    "n": 1200,
    "rate": 1.0,
    "lo": 0.996809,
    "hi": 1.0
   },
   "sentence_tpr_para": {
    "k": 695,
    "n": 1200,
    "rate": 0.579167,
    "lo": 0.551025,
    "hi": 0.606803
   },
   "translated_pooled": {
    "sentence_tpr": {
     "k": 2027,
     "n": 3760,
     "rate": 0.539096,
     "lo": 0.523131,
     "hi": 0.554981
    },
    "doc_attribution": {
     "k": 253,
     "n": 376,
     "rate": 0.672872,
     "lo": 0.62391,
     "hi": 0.718338
    }
   },
   "translated_by_condition": {
    "t1_ko": {
     "k": 460,
     "n": 900,
     "rate": 0.511111,
     "lo": 0.478475,
     "hi": 0.543652
    },
    "t1_zh": {
     "k": 576,
     "n": 1010,
     "rate": 0.570297,
     "lo": 0.539558,
     "hi": 0.600504
    },
    "t1_de": {
     "k": 596,
     "n": 1100,
     "rate": 0.541818,
     "lo": 0.51228,
     "hi": 0.571066
    },
    "t1_ar": {
     "k": 395,
     "n": 750,
     "rate": 0.526667,
     "lo": 0.490889,
     "hi": 0.562173
    }
   },
   "translated_doc_by_condition": {
    "t1_ko": {
     "k": 57,
     "n": 90,
     "rate": 0.633333,
     "lo": 0.530223,
     "hi": 0.725527
    },
    "t1_zh": {
     "k": 72,
     "n": 101,
     "rate": 0.712871,
     "lo": 0.61812,
     "hi": 0.792024
    },
    "t1_de": {
     "k": 75,
     "n": 110,
     "rate": 0.681818,
     "lo": 0.589903,
     "hi": 0.761462
    },
    "t1_ar": {
     "k": 49,
     "n": 75,
     "rate": 0.653333,
     "lo": 0.540547,
     "hi": 0.751177
    }
   },
   "extraction_ceiling_iid_doc": 0.709347,
   "observed_doc_rate": 0.672872,
   "doc_gap_to_ceiling": 0.036475,
   "id_free_pairs": 73304,
   "id_free_false_pairs": 57306,
   "id_free_rate": 0.781758
  },
  "cat6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "modality",
    "causation"
   ],
   "sentence_tpr_clean": {
    "k": 1200,
    "n": 1200,
    "rate": 1.0,
    "lo": 0.996809,
    "hi": 1.0
   },
   "sentence_tpr_para": {
    "k": 628,
    "n": 1200,
    "rate": 0.523333,
    "lo": 0.495045,
    "hi": 0.551473
   },
   "translated_pooled": {
    "sentence_tpr": {
     "k": 1745,
     "n": 3760,
     "rate": 0.464096,
     "lo": 0.4482,
     "hi": 0.480065
    },
    "doc_attribution": {
     "k": 194,
     "n": 376,
     "rate": 0.515957,
     "lo": 0.465539,
     "hi": 0.566053
    }
   },
   "translated_by_condition": {
    "t1_ko": {
     "k": 386,
     "n": 900,
     "rate": 0.428889,
     "lo": 0.396924,
     "hi": 0.461458
    },
    "t1_zh": {
     "k": 509,
     "n": 1010,
     "rate": 0.50396,
     "lo": 0.473169,
     "hi": 0.534722
    },
    "t1_de": {
     "k": 513,
     "n": 1100,
     "rate": 0.466364,
     "lo": 0.437051,
     "hi": 0.49591
    },
    "t1_ar": {
     "k": 337,
     "n": 750,
     "rate": 0.449333,
     "lo": 0.414082,
     "hi": 0.485101
    }
   },
   "translated_doc_by_condition": {
    "t1_ko": {
     "k": 43,
     "n": 90,
     "rate": 0.477778,
     "lo": 0.377621,
     "hi": 0.579754
    },
    "t1_zh": {
     "k": 54,
     "n": 101,
     "rate": 0.534653,
     "lo": 0.437897,
     "hi": 0.628871
    },
    "t1_de": {
     "k": 60,
     "n": 110,
     "rate": 0.545455,
     "lo": 0.452441,
     "hi": 0.635401
    },
    "t1_ar": {
     "k": 37,
     "n": 75,
     "rate": 0.493333,
     "lo": 0.3833,
     "hi": 0.604016
    }
   },
   "extraction_ceiling_iid_doc": 0.526338,
   "observed_doc_rate": 0.515957,
   "doc_gap_to_ceiling": 0.010381,
   "id_free_pairs": 73304,
   "id_free_false_pairs": 48733,
   "id_free_rate": 0.664807
  },
  "core6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent"
   ],
   "sentence_tpr_clean": {
    "k": 1200,
    "n": 1200,
    "rate": 1.0,
    "lo": 0.996809,
    "hi": 1.0
   },
   "sentence_tpr_para": {
    "k": 25,
    "n": 1200,
    "rate": 0.020833,
    "lo": 0.014151,
    "hi": 0.030574
   },
   "translated_pooled": {
    "sentence_tpr": {
     "k": 120,
     "n": 3760,
     "rate": 0.031915,
     "lo": 0.026757,
     "hi": 0.038028
    },
    "doc_attribution": {
     "k": 0,
     "n": 376,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.010113
    }
   },
   "translated_by_condition": {
    "t1_ko": {
     "k": 29,
     "n": 900,
     "rate": 0.032222,
     "lo": 0.022527,
     "hi": 0.045893
    },
    "t1_zh": {
     "k": 39,
     "n": 1010,
     "rate": 0.038614,
     "lo": 0.028374,
     "hi": 0.05235
    },
    "t1_de": {
     "k": 40,
     "n": 1100,
     "rate": 0.036364,
     "lo": 0.026817,
     "hi": 0.049137
    },
    "t1_ar": {
     "k": 12,
     "n": 750,
     "rate": 0.016,
     "lo": 0.009176,
     "hi": 0.027757
    }
   },
   "translated_doc_by_condition": {
    "t1_ko": {
     "k": 0,
     "n": 90,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.040936
    },
    "t1_zh": {
     "k": 0,
     "n": 101,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.036641
    },
    "t1_de": {
     "k": 0,
     "n": 110,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.033744
    },
    "t1_ar": {
     "k": 0,
     "n": 75,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.048724
    }
   },
   "extraction_ceiling_iid_doc": 1e-05,
   "observed_doc_rate": 0.0,
   "doc_gap_to_ceiling": 1e-05,
   "id_free_pairs": 73304,
   "id_free_false_pairs": 40,
   "id_free_rate": 0.000546
  },
  "robust7": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent",
    "modality"
   ],
   "sentence_tpr_clean": {
    "k": 1200,
    "n": 1200,
    "rate": 1.0,
    "lo": 0.996809,
    "hi": 1.0
   },
   "sentence_tpr_para": {
    "k": 25,
    "n": 1200,
    "rate": 0.020833,
    "lo": 0.014151,
    "hi": 0.030574
   },
   "translated_pooled": {
    "sentence_tpr": {
     "k": 120,
     "n": 3760,
     "rate": 0.031915,
     "lo": 0.026757,
     "hi": 0.038028
    },
    "doc_attribution": {
     "k": 0,
     "n": 376,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.010113
    }
   },
   "translated_by_condition": {
    "t1_ko": {
     "k": 29,
     "n": 900,
     "rate": 0.032222,
     "lo": 0.022527,
     "hi": 0.045893
    },
    "t1_zh": {
     "k": 39,
     "n": 1010,
     "rate": 0.038614,
     "lo": 0.028374,
     "hi": 0.05235
    },
    "t1_de": {
     "k": 40,
     "n": 1100,
     "rate": 0.036364,
     "lo": 0.026817,
     "hi": 0.049137
    },
    "t1_ar": {
     "k": 12,
     "n": 750,
     "rate": 0.016,
     "lo": 0.009176,
     "hi": 0.027757
    }
   },
   "translated_doc_by_condition": {
    "t1_ko": {
     "k": 0,
     "n": 90,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.040936
    },
    "t1_zh": {
     "k": 0,
     "n": 101,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.036641
    },
    "t1_de": {
     "k": 0,
     "n": 110,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.033744
    },
    "t1_ar": {
     "k": 0,
     "n": 75,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.048724
    }
   },
   "extraction_ceiling_iid_doc": 1e-05,
   "observed_doc_rate": 0.0,
   "doc_gap_to_ceiling": 1e-05,
   "id_free_pairs": 73304,
   "id_free_false_pairs": 40,
   "id_free_rate": 0.000546
  },
  "full9": {
   "fields": [
    "agent",
    "patient",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "sentence_tpr_clean": {
    "k": 1200,
    "n": 1200,
    "rate": 1.0,
    "lo": 0.996809,
    "hi": 1.0
   },
   "sentence_tpr_para": {
    "k": 14,
    "n": 1200,
    "rate": 0.011667,
    "lo": 0.006962,
    "hi": 0.019488
   },
   "translated_pooled": {
    "sentence_tpr": {
     "k": 38,
     "n": 3760,
     "rate": 0.010106,
     "lo": 0.007372,
     "hi": 0.013841
    },
    "doc_attribution": {
     "k": 0,
     "n": 376,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.010113
    }
   },
   "translated_by_condition": {
    "t1_ko": {
     "k": 5,
     "n": 900,
     "rate": 0.005556,
     "lo": 0.002375,
     "hi": 0.012939
    },
    "t1_zh": {
     "k": 11,
     "n": 1010,
     "rate": 0.010891,
     "lo": 0.006092,
     "hi": 0.019397
    },
    "t1_de": {
     "k": 17,
     "n": 1100,
     "rate": 0.015455,
     "lo": 0.009671,
     "hi": 0.02461
    },
    "t1_ar": {
     "k": 5,
     "n": 750,
     "rate": 0.006667,
     "lo": 0.002851,
     "hi": 0.01551
    }
   },
   "translated_doc_by_condition": {
    "t1_ko": {
     "k": 0,
     "n": 90,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.040936
    },
    "t1_zh": {
     "k": 0,
     "n": 101,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.036641
    },
    "t1_de": {
     "k": 0,
     "n": 110,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.033744
    },
    "t1_ar": {
     "k": 0,
     "n": 75,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.048724
    }
   },
   "extraction_ceiling_iid_doc": 0.0,
   "observed_doc_rate": 0.0,
   "doc_gap_to_ceiling": 0.0,
   "id_free_pairs": 73304,
   "id_free_false_pairs": 14,
   "id_free_rate": 0.000191
  }
 },
 "field_rescue_translated": {
  "cat4": {
   "base_sentence_tpr": 0.539096,
   "base_doc_attribution": 0.672872,
   "polarity": {
    "sentence_tpr_gain": 0.032979,
    "doc_attribution_gain": 0.042553
   },
   "quantity": {
    "sentence_tpr_gain": 0.13617,
    "doc_attribution_gain": 0.180851
   },
   "time_dir": {
    "sentence_tpr_gain": 0.16383,
    "doc_attribution_gain": 0.226064
   },
   "attribution": {
    "sentence_tpr_gain": 0.020479,
    "doc_attribution_gain": 0.026596
   }
  },
  "core6": {
   "base_sentence_tpr": 0.031915,
   "base_doc_attribution": 0.0,
   "polarity": {
    "sentence_tpr_gain": 0.000798,
    "doc_attribution_gain": 0.0
   },
   "quantity": {
    "sentence_tpr_gain": 0.006915,
    "doc_attribution_gain": 0.0
   },
   "time_dir": {
    "sentence_tpr_gain": 0.005319,
    "doc_attribution_gain": 0.0
   },
   "attribution": {
    "sentence_tpr_gain": 0.00133,
    "doc_attribution_gain": 0.0
   },
   "predicate": {
    "sentence_tpr_gain": 0.146543,
    "doc_attribution_gain": 0.109043
   },
   "agent": {
    "sentence_tpr_gain": 0.052926,
    "doc_attribution_gain": 0.00266
   }
  }
 },
 "repetition": {
  "doc_distinct_clean_core6_summary": {
   "mean": 9.6,
   "min": 6,
   "max": 10,
   "docs_repeat": 28
  },
  "bins": {
   "no_repeat_10_of_10": {
    "n_docs": 92,
    "mean_distinct_clean_core6": 10.0,
    "cat4_doc_attribution_mean": 0.638587,
    "core6_doc_attribution_mean": 0.0
   },
   "repeat_le_9_of_10": {
    "n_docs": 28,
    "mean_distinct_clean_core6": 8.285714,
    "cat4_doc_attribution_mean": 0.744048,
    "core6_doc_attribution_mean": 0.0
   }
  },
  "core6_false_pairs_by_query_bin": {
   "no_repeat_10_of_10": 21,
   "repeat_le_9_of_10": 19
  }
 },
 "false_pair_anatomy_core6": {
  "n_query_units": 7,
  "units": [
   {
    "cond": "clean",
    "qdoc": "RD042",
    "title": "Tau Coronae Borealis",
    "n_false_rdocs": 1,
    "max_matched": 5,
    "sentences_present": 10,
    "distinct_translated_core6": 6,
    "top_record_share": 0.4,
    "top_record": {
     "polarity": "positive",
     "quantity": 1,
     "time_dir": "none",
     "attribution": "none",
     "predicate": "BE",
     "agent": null
    },
    "clean_distinct_core6": 6,
    "translated_sentence_tpr": 1.0
   },
   {
    "cond": "t1_ar",
    "qdoc": "RD052",
    "title": "Simultaneous exhibition",
    "n_false_rdocs": 5,
    "max_matched": 6,
    "sentences_present": 10,
    "distinct_translated_core6": 5,
    "top_record_share": 0.6,
    "top_record": {
     "polarity": "positive",
     "quantity": null,
     "time_dir": "none",
     "attribution": "none",
     "predicate": null,
     "agent": null
    },
    "clean_distinct_core6": 10,
    "translated_sentence_tpr": 0.0
   },
   {
    "cond": "t1_de",
    "qdoc": "RD045",
    "title": "Prasophyllum keltonii",
    "n_false_rdocs": 2,
    "max_matched": 5,
    "sentences_present": 10,
    "distinct_translated_core6": 6,
    "top_record_share": 0.4,
    "top_record": {
     "polarity": "positive",
     "quantity": 1,
     "time_dir": "none",
     "attribution": "none",
     "predicate": "IS",
     "agent": null
    },
    "clean_distinct_core6": 7,
    "translated_sentence_tpr": 0.2
   },
   {
    "cond": "t1_ko",
    "qdoc": "RD075",
    "title": "Kinmel Bay and Towyn",
    "n_false_rdocs": 5,
    "max_matched": 5,
    "sentences_present": 10,
    "distinct_translated_core6": 4,
    "top_record_share": 0.5,
    "top_record": {
     "polarity": "positive",
     "quantity": null,
     "time_dir": "none",
     "attribution": "none",
     "predicate": null,
     "agent": null
    },
    "clean_distinct_core6": 9,
    "translated_sentence_tpr": 0.0
   },
   {
    "cond": "t1_zh",
    "qdoc": "RD052",
    "title": "Simultaneous exhibition",
    "n_false_rdocs": 11,
    "max_matched": 5,
    "sentences_present": 10,
    "distinct_translated_core6": 6,
    "top_record_share": 0.5,
    "top_record": {
     "polarity": "positive",
     "quantity": 1,
     "time_dir": "none",
     "attribution": "none",
     "predicate": "BE",
     "agent": null
    },
    "clean_distinct_core6": 10,
    "translated_sentence_tpr": 0.0
   },
   {
    "cond": "t1_zh",
    "qdoc": "RD055",
    "title": "Nashoba County, Indian Territory",
    "n_false_rdocs": 5,
    "max_matched": 8,
    "sentences_present": 10,
    "distinct_translated_core6": 3,
    "top_record_share": 0.6,
    "top_record": {
     "polarity": "positive",
     "quantity": null,
     "time_dir": "none",
     "attribution": "none",
     "predicate": null,
     "agent": null
    },
    "clean_distinct_core6": 10,
    "translated_sentence_tpr": 0.0
   },
   {
    "cond": "t1_zh",
    "qdoc": "RD083",
    "title": "Steung Trang district",
    "n_false_rdocs": 11,
    "max_matched": 7,
    "sentences_present": 10,
    "distinct_translated_core6": 4,
    "top_record_share": 0.5,
    "top_record": {
     "polarity": "positive",
     "quantity": 1,
     "time_dir": "none",
     "attribution": "none",
     "predicate": "BE",
     "agent": null
    },
    "clean_distinct_core6": 8,
    "translated_sentence_tpr": 0.1
   }
  ]
 },
 "sentence_length_bins": [
  {
   "bin": 1,
   "word_range": [
    10,
    15
   ],
   "n": 940,
   "cat4_sentence_tpr": 0.561702,
   "core6_sentence_tpr": 0.03617
  },
  {
   "bin": 2,
   "word_range": [
    15,
    20
   ],
   "n": 940,
   "cat4_sentence_tpr": 0.579787,
   "core6_sentence_tpr": 0.035106
  },
  {
   "bin": 3,
   "word_range": [
    20,
    26
   ],
   "n": 940,
   "cat4_sentence_tpr": 0.501064,
   "core6_sentence_tpr": 0.032979
  },
  {
   "bin": 4,
   "word_range": [
    26,
    45
   ],
   "n": 940,
   "cat4_sentence_tpr": 0.51383,
   "core6_sentence_tpr": 0.023404
  }
 ],
 "sentence_length_correlation": {
  "cat4_spearman": -0.0512,
  "core6_spearman": -0.0112
 },
 "document_length_bins": [
  {
   "bin": 1,
   "n_docs": 30,
   "word_range": [
    150,
    191
   ],
   "cat4_doc_attribution_mean": 0.761111,
   "core6_doc_attribution_mean": 0.0
  },
  {
   "bin": 2,
   "n_docs": 30,
   "word_range": [
    192,
    214
   ],
   "cat4_doc_attribution_mean": 0.638889,
   "core6_doc_attribution_mean": 0.0
  },
  {
   "bin": 3,
   "n_docs": 30,
   "word_range": [
    215,
    238
   ],
   "cat4_doc_attribution_mean": 0.619444,
   "core6_doc_attribution_mean": 0.0
  },
  {
   "bin": 4,
   "n_docs": 30,
   "word_range": [
    238,
    300
   ],
   "cat4_doc_attribution_mean": 0.633333,
   "core6_doc_attribution_mean": 0.0
  }
 ],
 "verification": {
  "cat4_translated_sentence_tpr_committed": {
   "computed": 0.539096,
   "committed": 0.539096,
   "matches": true
  },
  "cat4_translated_doc_committed": {
   "computed": 0.672872,
   "committed": 0.672872,
   "matches": true
  },
  "core6_translated_doc_committed": {
   "computed": 0.0,
   "committed": 0.0,
   "matches": true
  },
  "core6_false_pairs_committed_40": {
   "computed": 40,
   "committed": 40,
   "matches": true
  },
  "cat4_false_pairs_committed_57306": {
   "computed": 57306,
   "committed": 57306,
   "matches": true
  }
 }
}
```

## 3. Open domain (X1 gemini-3.1-flash-lite)

```json
{
 "n_docs": 12,
 "n_sentences": 120,
 "conditions": [
  "clean",
  "para",
  "t1_ko",
  "t1_zh",
  "t1_de",
  "t1_ar"
 ],
 "per_field": {
  "agent": {
   "k": 485,
   "n": 720,
   "rate": 0.673611,
   "lo": 0.638519,
   "hi": 0.706861,
   "by_condition": {
    "clean": {
     "k": 120,
     "n": 120,
     "rate": 1.0,
     "lo": 0.968981,
     "hi": 1.0
    },
    "para": {
     "k": 72,
     "n": 120,
     "rate": 0.6,
     "lo": 0.51056,
     "hi": 0.683236
    },
    "t1_ko": {
     "k": 70,
     "n": 120,
     "rate": 0.583333,
     "lo": 0.49388,
     "hi": 0.667616
    },
    "t1_zh": {
     "k": 68,
     "n": 120,
     "rate": 0.566667,
     "lo": 0.477299,
     "hi": 0.651898
    },
    "t1_de": {
     "k": 75,
     "n": 120,
     "rate": 0.625,
     "lo": 0.53577,
     "hi": 0.706476
    },
    "t1_ar": {
     "k": 80,
     "n": 120,
     "rate": 0.666667,
     "lo": 0.578311,
     "hi": 0.744683
    }
   }
  },
  "patient": {
   "k": 462,
   "n": 720,
   "rate": 0.641667,
   "lo": 0.605975,
   "hi": 0.675855,
   "by_condition": {
    "clean": {
     "k": 112,
     "n": 120,
     "rate": 0.933333,
     "lo": 0.873949,
     "hi": 0.965835
    },
    "para": {
     "k": 46,
     "n": 120,
     "rate": 0.383333,
     "lo": 0.301245,
     "hi": 0.472659
    },
    "t1_ko": {
     "k": 78,
     "n": 120,
     "rate": 0.65,
     "lo": 0.561213,
     "hi": 0.729481
    },
    "t1_zh": {
     "k": 75,
     "n": 120,
     "rate": 0.625,
     "lo": 0.53577,
     "hi": 0.706476
    },
    "t1_de": {
     "k": 75,
     "n": 120,
     "rate": 0.625,
     "lo": 0.53577,
     "hi": 0.706476
    },
    "t1_ar": {
     "k": 76,
     "n": 120,
     "rate": 0.633333,
     "lo": 0.544224,
     "hi": 0.714171
    }
   }
  },
  "predicate": {
   "k": 496,
   "n": 720,
   "rate": 0.688889,
   "lo": 0.654146,
   "hi": 0.721627,
   "by_condition": {
    "clean": {
     "k": 120,
     "n": 120,
     "rate": 1.0,
     "lo": 0.968981,
     "hi": 1.0
    },
    "para": {
     "k": 8,
     "n": 120,
     "rate": 0.066667,
     "lo": 0.034165,
     "hi": 0.126051
    },
    "t1_ko": {
     "k": 89,
     "n": 120,
     "rate": 0.741667,
     "lo": 0.656715,
     "hi": 0.811626
    },
    "t1_zh": {
     "k": 96,
     "n": 120,
     "rate": 0.8,
     "lo": 0.719633,
     "hi": 0.861755
    },
    "t1_de": {
     "k": 87,
     "n": 120,
     "rate": 0.725,
     "lo": 0.63907,
     "hi": 0.796971
    },
    "t1_ar": {
     "k": 96,
     "n": 120,
     "rate": 0.8,
     "lo": 0.719633,
     "hi": 0.861755
    }
   }
  },
  "polarity": {
   "k": 643,
   "n": 720,
   "rate": 0.893056,
   "lo": 0.86836,
   "hi": 0.91358,
   "by_condition": {
    "clean": {
     "k": 109,
     "n": 120,
     "rate": 0.908333,
     "lo": 0.843292,
     "hi": 0.948043
    },
    "para": {
     "k": 98,
     "n": 120,
     "rate": 0.816667,
     "lo": 0.737991,
     "hi": 0.875697
    },
    "t1_ko": {
     "k": 109,
     "n": 120,
     "rate": 0.908333,
     "lo": 0.843292,
     "hi": 0.948043
    },
    "t1_zh": {
     "k": 109,
     "n": 120,
     "rate": 0.908333,
     "lo": 0.843292,
     "hi": 0.948043
    },
    "t1_de": {
     "k": 109,
     "n": 120,
     "rate": 0.908333,
     "lo": 0.843292,
     "hi": 0.948043
    },
    "t1_ar": {
     "k": 109,
     "n": 120,
     "rate": 0.908333,
     "lo": 0.843292,
     "hi": 0.948043
    }
   }
  },
  "quantity": {
   "k": 714,
   "n": 720,
   "rate": 0.991667,
   "lo": 0.981939,
   "hi": 0.996175,
   "by_condition": {
    "clean": {
     "k": 120,
     "n": 120,
     "rate": 1.0,
     "lo": 0.968981,
     "hi": 1.0
    },
    "para": {
     "k": 119,
     "n": 120,
     "rate": 0.991667,
     "lo": 0.954304,
     "hi": 0.998527
    },
    "t1_ko": {
     "k": 118,
     "n": 120,
     "rate": 0.983333,
     "lo": 0.941264,
     "hi": 0.995417
    },
    "t1_zh": {
     "k": 120,
     "n": 120,
     "rate": 1.0,
     "lo": 0.968981,
     "hi": 1.0
    },
    "t1_de": {
     "k": 119,
     "n": 120,
     "rate": 0.991667,
     "lo": 0.954304,
     "hi": 0.998527
    },
    "t1_ar": {
     "k": 118,
     "n": 120,
     "rate": 0.983333,
     "lo": 0.941264,
     "hi": 0.995417
    }
   }
  },
  "time_dir": {
   "k": 613,
   "n": 720,
   "rate": 0.851389,
   "lo": 0.823544,
   "hi": 0.875504,
   "by_condition": {
    "clean": {
     "k": 101,
     "n": 120,
     "rate": 0.841667,
     "lo": 0.765907,
     "hi": 0.89623
    },
    "para": {
     "k": 103,
     "n": 120,
     "rate": 0.858333,
     "lo": 0.784805,
     "hi": 0.909631
    },
    "t1_ko": {
     "k": 101,
     "n": 120,
     "rate": 0.841667,
     "lo": 0.765907,
     "hi": 0.89623
    },
    "t1_zh": {
     "k": 103,
     "n": 120,
     "rate": 0.858333,
     "lo": 0.784805,
     "hi": 0.909631
    },
    "t1_de": {
     "k": 102,
     "n": 120,
     "rate": 0.85,
     "lo": 0.775325,
     "hi": 0.902962
    },
    "t1_ar": {
     "k": 103,
     "n": 120,
     "rate": 0.858333,
     "lo": 0.784805,
     "hi": 0.909631
    }
   }
  },
  "modality": {
   "k": 700,
   "n": 720,
   "rate": 0.972222,
   "lo": 0.957485,
   "hi": 0.981947,
   "by_condition": {
    "clean": {
     "k": 119,
     "n": 120,
     "rate": 0.991667,
     "lo": 0.954304,
     "hi": 0.998527
    },
    "para": {
     "k": 112,
     "n": 120,
     "rate": 0.933333,
     "lo": 0.873949,
     "hi": 0.965835
    },
    "t1_ko": {
     "k": 120,
     "n": 120,
     "rate": 1.0,
     "lo": 0.968981,
     "hi": 1.0
    },
    "t1_zh": {
     "k": 120,
     "n": 120,
     "rate": 1.0,
     "lo": 0.968981,
     "hi": 1.0
    },
    "t1_de": {
     "k": 110,
     "n": 120,
     "rate": 0.916667,
     "lo": 0.853378,
     "hi": 0.954106
    },
    "t1_ar": {
     "k": 119,
     "n": 120,
     "rate": 0.991667,
     "lo": 0.954304,
     "hi": 0.998527
    }
   }
  },
  "attribution": {
   "k": 707,
   "n": 720,
   "rate": 0.981944,
   "lo": 0.969355,
   "hi": 0.989418,
   "by_condition": {
    "clean": {
     "k": 119,
     "n": 120,
     "rate": 0.991667,
     "lo": 0.954304,
     "hi": 0.998527
    },
    "para": {
     "k": 117,
     "n": 120,
     "rate": 0.975,
     "lo": 0.92907,
     "hi": 0.991462
    },
    "t1_ko": {
     "k": 116,
     "n": 120,
     "rate": 0.966667,
     "lo": 0.91742,
     "hi": 0.986962
    },
    "t1_zh": {
     "k": 119,
     "n": 120,
     "rate": 0.991667,
     "lo": 0.954304,
     "hi": 0.998527
    },
    "t1_de": {
     "k": 118,
     "n": 120,
     "rate": 0.983333,
     "lo": 0.941264,
     "hi": 0.995417
    },
    "t1_ar": {
     "k": 118,
     "n": 120,
     "rate": 0.983333,
     "lo": 0.941264,
     "hi": 0.995417
    }
   }
  },
  "causation": {
   "k": 634,
   "n": 720,
   "rate": 0.880556,
   "lo": 0.854824,
   "hi": 0.902248,
   "by_condition": {
    "clean": {
     "k": 107,
     "n": 120,
     "rate": 0.891667,
     "lo": 0.823446,
     "hi": 0.935589
    },
    "para": {
     "k": 103,
     "n": 120,
     "rate": 0.858333,
     "lo": 0.784805,
     "hi": 0.909631
    },
    "t1_ko": {
     "k": 106,
     "n": 120,
     "rate": 0.883333,
     "lo": 0.813666,
     "hi": 0.929219
    },
    "t1_zh": {
     "k": 106,
     "n": 120,
     "rate": 0.883333,
     "lo": 0.813666,
     "hi": 0.929219
    },
    "t1_de": {
     "k": 107,
     "n": 120,
     "rate": 0.891667,
     "lo": 0.823446,
     "hi": 0.935589
    },
    "t1_ar": {
     "k": 105,
     "n": 120,
     "rate": 0.875,
     "lo": 0.803971,
     "hi": 0.922765
    }
   }
  }
 },
 "field_class_recovery": {
  "closed_categorical": 0.9295,
  "modal_relational": 0.9264,
  "open_lexical": 0.6681
 },
 "contracts": {
  "cat4": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution"
   ],
   "by_condition": {
    "clean": {
     "sentence_tpr": {
      "k": 92,
      "n": 120,
      "rate": 0.766667,
      "lo": 0.683446,
      "hi": 0.833344
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    },
    "para": {
     "sentence_tpr": {
      "k": 81,
      "n": 120,
      "rate": 0.675,
      "lo": 0.586902,
      "hi": 0.752241
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    },
    "t1_ko": {
     "sentence_tpr": {
      "k": 87,
      "n": 120,
      "rate": 0.725,
      "lo": 0.63907,
      "hi": 0.796971
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    },
    "t1_zh": {
     "sentence_tpr": {
      "k": 94,
      "n": 120,
      "rate": 0.783333,
      "lo": 0.701456,
      "hi": 0.847633
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    },
    "t1_de": {
     "sentence_tpr": {
      "k": 91,
      "n": 120,
      "rate": 0.758333,
      "lo": 0.674499,
      "hi": 0.826142
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    },
    "t1_ar": {
     "sentence_tpr": {
      "k": 92,
      "n": 120,
      "rate": 0.766667,
      "lo": 0.683446,
      "hi": 0.833344
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    }
   },
   "pooled_text": {
    "sentence_tpr": {
     "k": 537,
     "n": 720,
     "rate": 0.745833,
     "lo": 0.712784,
     "hi": 0.776274
    },
    "doc_attribution": {
     "k": 72,
     "n": 72,
     "rate": 1.0,
     "lo": 0.949349,
     "hi": 1.0
    }
   },
   "pooled_translated": {
    "sentence_tpr": {
     "k": 364,
     "n": 480,
     "rate": 0.758333,
     "lo": 0.718082,
     "hi": 0.794482
    },
    "doc_attribution": {
     "k": 48,
     "n": 48,
     "rate": 1.0,
     "lo": 0.9259,
     "hi": 1.0
    }
   },
   "clean_doc_attribution": {
    "k": 12,
    "n": 12,
    "rate": 1.0,
    "lo": 0.757506,
    "hi": 1.0
   },
   "para_doc_attribution": {
    "k": 12,
    "n": 12,
    "rate": 1.0,
    "lo": 0.757506,
    "hi": 1.0
   }
  },
  "cat6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "modality",
    "causation"
   ],
   "by_condition": {
    "clean": {
     "sentence_tpr": {
      "k": 79,
      "n": 120,
      "rate": 0.658333,
      "lo": 0.569748,
      "hi": 0.737096
     },
     "doc_attribution": {
      "k": 11,
      "n": 12,
      "rate": 0.916667,
      "lo": 0.64612,
      "hi": 0.985135
     }
    },
    "para": {
     "sentence_tpr": {
      "k": 60,
      "n": 120,
      "rate": 0.5,
      "lo": 0.411939,
      "hi": 0.588061
     },
     "doc_attribution": {
      "k": 7,
      "n": 12,
      "rate": 0.583333,
      "lo": 0.319511,
      "hi": 0.80674
     }
    },
    "t1_ko": {
     "sentence_tpr": {
      "k": 76,
      "n": 120,
      "rate": 0.633333,
      "lo": 0.544224,
      "hi": 0.714171
     },
     "doc_attribution": {
      "k": 10,
      "n": 12,
      "rate": 0.833333,
      "lo": 0.551969,
      "hi": 0.953035
     }
    },
    "t1_zh": {
     "sentence_tpr": {
      "k": 81,
      "n": 120,
      "rate": 0.675,
      "lo": 0.586902,
      "hi": 0.752241
     },
     "doc_attribution": {
      "k": 11,
      "n": 12,
      "rate": 0.916667,
      "lo": 0.64612,
      "hi": 0.985135
     }
    },
    "t1_de": {
     "sentence_tpr": {
      "k": 73,
      "n": 120,
      "rate": 0.608333,
      "lo": 0.518938,
      "hi": 0.691008
     },
     "doc_attribution": {
      "k": 11,
      "n": 12,
      "rate": 0.916667,
      "lo": 0.64612,
      "hi": 0.985135
     }
    },
    "t1_ar": {
     "sentence_tpr": {
      "k": 78,
      "n": 120,
      "rate": 0.65,
      "lo": 0.561213,
      "hi": 0.729481
     },
     "doc_attribution": {
      "k": 11,
      "n": 12,
      "rate": 0.916667,
      "lo": 0.64612,
      "hi": 0.985135
     }
    }
   },
   "pooled_text": {
    "sentence_tpr": {
     "k": 447,
     "n": 720,
     "rate": 0.620833,
     "lo": 0.584841,
     "hi": 0.655543
    },
    "doc_attribution": {
     "k": 61,
     "n": 72,
     "rate": 0.847222,
     "lo": 0.746777,
     "hi": 0.912493
    }
   },
   "pooled_translated": {
    "sentence_tpr": {
     "k": 308,
     "n": 480,
     "rate": 0.641667,
     "lo": 0.597801,
     "hi": 0.683283
    },
    "doc_attribution": {
     "k": 43,
     "n": 48,
     "rate": 0.895833,
     "lo": 0.778326,
     "hi": 0.954678
    }
   },
   "clean_doc_attribution": {
    "k": 11,
    "n": 12,
    "rate": 0.916667,
    "lo": 0.64612,
    "hi": 0.985135
   },
   "para_doc_attribution": {
    "k": 7,
    "n": 12,
    "rate": 0.583333,
    "lo": 0.319511,
    "hi": 0.80674
   }
  },
  "core6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent"
   ],
   "by_condition": {
    "clean": {
     "sentence_tpr": {
      "k": 92,
      "n": 120,
      "rate": 0.766667,
      "lo": 0.683446,
      "hi": 0.833344
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    },
    "para": {
     "sentence_tpr": {
      "k": 5,
      "n": 120,
      "rate": 0.041667,
      "lo": 0.017927,
      "hi": 0.093841
     },
     "doc_attribution": {
      "k": 0,
      "n": 12,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.242494
     }
    },
    "t1_ko": {
     "sentence_tpr": {
      "k": 41,
      "n": 120,
      "rate": 0.341667,
      "lo": 0.262904,
      "hi": 0.430252
     },
     "doc_attribution": {
      "k": 3,
      "n": 12,
      "rate": 0.25,
      "lo": 0.088942,
      "hi": 0.532305
     }
    },
    "t1_zh": {
     "sentence_tpr": {
      "k": 41,
      "n": 120,
      "rate": 0.341667,
      "lo": 0.262904,
      "hi": 0.430252
     },
     "doc_attribution": {
      "k": 2,
      "n": 12,
      "rate": 0.166667,
      "lo": 0.046965,
      "hi": 0.448031
     }
    },
    "t1_de": {
     "sentence_tpr": {
      "k": 41,
      "n": 120,
      "rate": 0.341667,
      "lo": 0.262904,
      "hi": 0.430252
     },
     "doc_attribution": {
      "k": 3,
      "n": 12,
      "rate": 0.25,
      "lo": 0.088942,
      "hi": 0.532305
     }
    },
    "t1_ar": {
     "sentence_tpr": {
      "k": 50,
      "n": 120,
      "rate": 0.416667,
      "lo": 0.332384,
      "hi": 0.50612
     },
     "doc_attribution": {
      "k": 4,
      "n": 12,
      "rate": 0.333333,
      "lo": 0.13812,
      "hi": 0.609378
     }
    }
   },
   "pooled_text": {
    "sentence_tpr": {
     "k": 270,
     "n": 720,
     "rate": 0.375,
     "lo": 0.340389,
     "hi": 0.410938
    },
    "doc_attribution": {
     "k": 24,
     "n": 72,
     "rate": 0.333333,
     "lo": 0.235346,
     "hi": 0.448204
    }
   },
   "pooled_translated": {
    "sentence_tpr": {
     "k": 173,
     "n": 480,
     "rate": 0.360417,
     "lo": 0.31873,
     "hi": 0.40432
    },
    "doc_attribution": {
     "k": 12,
     "n": 48,
     "rate": 0.25,
     "lo": 0.149206,
     "hi": 0.387844
    }
   },
   "clean_doc_attribution": {
    "k": 12,
    "n": 12,
    "rate": 1.0,
    "lo": 0.757506,
    "hi": 1.0
   },
   "para_doc_attribution": {
    "k": 0,
    "n": 12,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.242494
   }
  },
  "robust7": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent",
    "modality"
   ],
   "by_condition": {
    "clean": {
     "sentence_tpr": {
      "k": 91,
      "n": 120,
      "rate": 0.758333,
      "lo": 0.674499,
      "hi": 0.826142
     },
     "doc_attribution": {
      "k": 12,
      "n": 12,
      "rate": 1.0,
      "lo": 0.757506,
      "hi": 1.0
     }
    },
    "para": {
     "sentence_tpr": {
      "k": 4,
      "n": 120,
      "rate": 0.033333,
      "lo": 0.013038,
      "hi": 0.08258
     },
     "doc_attribution": {
      "k": 0,
      "n": 12,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.242494
     }
    },
    "t1_ko": {
     "sentence_tpr": {
      "k": 41,
      "n": 120,
      "rate": 0.341667,
      "lo": 0.262904,
      "hi": 0.430252
     },
     "doc_attribution": {
      "k": 3,
      "n": 12,
      "rate": 0.25,
      "lo": 0.088942,
      "hi": 0.532305
     }
    },
    "t1_zh": {
     "sentence_tpr": {
      "k": 41,
      "n": 120,
      "rate": 0.341667,
      "lo": 0.262904,
      "hi": 0.430252
     },
     "doc_attribution": {
      "k": 2,
      "n": 12,
      "rate": 0.166667,
      "lo": 0.046965,
      "hi": 0.448031
     }
    },
    "t1_de": {
     "sentence_tpr": {
      "k": 36,
      "n": 120,
      "rate": 0.3,
      "lo": 0.225256,
      "hi": 0.387151
     },
     "doc_attribution": {
      "k": 2,
      "n": 12,
      "rate": 0.166667,
      "lo": 0.046965,
      "hi": 0.448031
     }
    },
    "t1_ar": {
     "sentence_tpr": {
      "k": 49,
      "n": 120,
      "rate": 0.408333,
      "lo": 0.324561,
      "hi": 0.497792
     },
     "doc_attribution": {
      "k": 4,
      "n": 12,
      "rate": 0.333333,
      "lo": 0.13812,
      "hi": 0.609378
     }
    }
   },
   "pooled_text": {
    "sentence_tpr": {
     "k": 262,
     "n": 720,
     "rate": 0.363889,
     "lo": 0.329555,
     "hi": 0.399668
    },
    "doc_attribution": {
     "k": 23,
     "n": 72,
     "rate": 0.319444,
     "lo": 0.223256,
     "hi": 0.433923
    }
   },
   "pooled_translated": {
    "sentence_tpr": {
     "k": 167,
     "n": 480,
     "rate": 0.347917,
     "lo": 0.306666,
     "hi": 0.391582
    },
    "doc_attribution": {
     "k": 11,
     "n": 48,
     "rate": 0.229167,
     "lo": 0.133078,
     "hi": 0.365393
    }
   },
   "clean_doc_attribution": {
    "k": 12,
    "n": 12,
    "rate": 1.0,
    "lo": 0.757506,
    "hi": 1.0
   },
   "para_doc_attribution": {
    "k": 0,
    "n": 12,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.242494
   }
  },
  "full9": {
   "fields": [
    "agent",
    "patient",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "by_condition": {
    "clean": {
     "sentence_tpr": {
      "k": 73,
      "n": 120,
      "rate": 0.608333,
      "lo": 0.518938,
      "hi": 0.691008
     },
     "doc_attribution": {
      "k": 10,
      "n": 12,
      "rate": 0.833333,
      "lo": 0.551969,
      "hi": 0.953035
     }
    },
    "para": {
     "sentence_tpr": {
      "k": 2,
      "n": 120,
      "rate": 0.016667,
      "lo": 0.004583,
      "hi": 0.058736
     },
     "doc_attribution": {
      "k": 0,
      "n": 12,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.242494
     }
    },
    "t1_ko": {
     "sentence_tpr": {
      "k": 26,
      "n": 120,
      "rate": 0.216667,
      "lo": 0.152367,
      "hi": 0.298544
     },
     "doc_attribution": {
      "k": 1,
      "n": 12,
      "rate": 0.083333,
      "lo": 0.014865,
      "hi": 0.35388
     }
    },
    "t1_zh": {
     "sentence_tpr": {
      "k": 19,
      "n": 120,
      "rate": 0.158333,
      "lo": 0.10377,
      "hi": 0.234093
     },
     "doc_attribution": {
      "k": 0,
      "n": 12,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.242494
     }
    },
    "t1_de": {
     "sentence_tpr": {
      "k": 20,
      "n": 120,
      "rate": 0.166667,
      "lo": 0.11056,
      "hi": 0.243453
     },
     "doc_attribution": {
      "k": 0,
      "n": 12,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.242494
     }
    },
    "t1_ar": {
     "sentence_tpr": {
      "k": 32,
      "n": 120,
      "rate": 0.266667,
      "lo": 0.195685,
      "hi": 0.352124
     },
     "doc_attribution": {
      "k": 2,
      "n": 12,
      "rate": 0.166667,
      "lo": 0.046965,
      "hi": 0.448031
     }
    }
   },
   "pooled_text": {
    "sentence_tpr": {
     "k": 172,
     "n": 720,
     "rate": 0.238889,
     "lo": 0.20918,
     "hi": 0.271369
    },
    "doc_attribution": {
     "k": 13,
     "n": 72,
     "rate": 0.180556,
     "lo": 0.108668,
     "hi": 0.284803
    }
   },
   "pooled_translated": {
    "sentence_tpr": {
     "k": 97,
     "n": 480,
     "rate": 0.202083,
     "lo": 0.168591,
     "hi": 0.240307
    },
    "doc_attribution": {
     "k": 3,
     "n": 48,
     "rate": 0.0625,
     "lo": 0.021483,
     "hi": 0.168354
    }
   },
   "clean_doc_attribution": {
    "k": 10,
    "n": 12,
    "rate": 0.833333,
    "lo": 0.551969,
    "hi": 0.953035
   },
   "para_doc_attribution": {
    "k": 0,
    "n": 12,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.242494
   }
  }
 },
 "field_rescue": {
  "cat4": {
   "base_sentence_tpr": 0.745833,
   "base_doc_attribution": 1.0,
   "polarity": {
    "sentence_tpr_gain": 0.081944,
    "doc_attribution_gain": 0.0
   },
   "quantity": {
    "sentence_tpr_gain": 0.005556,
    "doc_attribution_gain": 0.0
   },
   "time_dir": {
    "sentence_tpr_gain": 0.123611,
    "doc_attribution_gain": 0.0
   },
   "attribution": {
    "sentence_tpr_gain": 0.015278,
    "doc_attribution_gain": 0.0
   }
  },
  "core6": {
   "base_sentence_tpr": 0.375,
   "base_doc_attribution": 0.333333,
   "polarity": {
    "sentence_tpr_gain": 0.027778,
    "doc_attribution_gain": 0.055556
   },
   "quantity": {
    "sentence_tpr_gain": 0.001389,
    "doc_attribution_gain": 0.0
   },
   "time_dir": {
    "sentence_tpr_gain": 0.0625,
    "doc_attribution_gain": 0.069444
   },
   "attribution": {
    "sentence_tpr_gain": 0.005556,
    "doc_attribution_gain": 0.013889
   },
   "predicate": {
    "sentence_tpr_gain": 0.116667,
    "doc_attribution_gain": 0.236111
   },
   "agent": {
    "sentence_tpr_gain": 0.170833,
    "doc_attribution_gain": 0.416667
   }
  }
 },
 "id_free_doc_null": {
  "cat4": {
   "pairs": 792,
   "false_pairs": 0
  },
  "cat6": {
   "pairs": 792,
   "false_pairs": 0
  },
  "core6": {
   "pairs": 792,
   "false_pairs": 0
  },
  "robust7": {
   "pairs": 792,
   "false_pairs": 0
  },
  "full9": {
   "pairs": 792,
   "false_pairs": 0
  }
 },
 "sentence_length_bins": [
  {
   "bin": 1,
   "word_range": [
    8,
    13
   ],
   "n": 180,
   "cat4_sentence_tpr": 0.811111,
   "core6_sentence_tpr": 0.383333
  },
  {
   "bin": 2,
   "word_range": [
    13,
    15
   ],
   "n": 180,
   "cat4_sentence_tpr": 0.716667,
   "core6_sentence_tpr": 0.35
  },
  {
   "bin": 3,
   "word_range": [
    15,
    18
   ],
   "n": 180,
   "cat4_sentence_tpr": 0.694444,
   "core6_sentence_tpr": 0.372222
  },
  {
   "bin": 4,
   "word_range": [
    18,
    23
   ],
   "n": 180,
   "cat4_sentence_tpr": 0.761111,
   "core6_sentence_tpr": 0.394444
  }
 ],
 "document_length_bins": [
  {
   "bin": 1,
   "n_docs": 4,
   "word_range": [
    132,
    142
   ]
  },
  {
   "bin": 2,
   "n_docs": 4,
   "word_range": [
    149,
    157
   ]
  },
  {
   "bin": 3,
   "n_docs": 4,
   "word_range": [
    158,
    184
   ]
  }
 ],
 "verification": {
  "cat4_clean_sentence_tpr": {
   "computed": 0.766667,
   "committed": 0.766667,
   "matches": true
  },
  "cat4_clean_doc": {
   "computed": 1.0,
   "committed": 1.0,
   "matches": true
  },
  "core6_para_sentence_tpr": {
   "computed": 0.041667,
   "committed": 0.041667,
   "matches": true
  },
  "cat4_idfree_0_of_792": {
   "computed": 0,
   "committed": 0,
   "matches": true
  }
 }
}
```

## 4. Neural frontend (Qwen3-0.6B, 4,800 translations)

```json
{
 "model": "Qwen3-0.6B (local, GGUF Q4_K_M)",
 "n_records": 4800,
 "conditions": [
  "rt",
  "ko",
  "hi",
  "zh",
  "ar",
  "de"
 ],
 "per_field": {
  "agent": {
   "k": 177,
   "n": 4800,
   "rate": 0.036875,
   "lo": 0.031903,
   "hi": 0.042587,
   "by_condition": {
    "rt": {
     "k": 3,
     "n": 800,
     "rate": 0.00375,
     "lo": 0.001276,
     "hi": 0.010967
    },
    "ko": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779
    },
    "hi": {
     "k": 65,
     "n": 800,
     "rate": 0.08125,
     "lo": 0.064258,
     "hi": 0.102244
    },
    "zh": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779
    },
    "ar": {
     "k": 95,
     "n": 800,
     "rate": 0.11875,
     "lo": 0.098135,
     "hi": 0.143009
    },
    "de": {
     "k": 14,
     "n": 800,
     "rate": 0.0175,
     "lo": 0.010453,
     "hi": 0.029159
    }
   }
  },
  "patient": {
   "k": 625,
   "n": 4800,
   "rate": 0.130208,
   "lo": 0.120983,
   "hi": 0.140025,
   "by_condition": {
    "rt": {
     "k": 61,
     "n": 800,
     "rate": 0.07625,
     "lo": 0.059817,
     "hi": 0.096733
    },
    "ko": {
     "k": 133,
     "n": 800,
     "rate": 0.16625,
     "lo": 0.142058,
     "hi": 0.193632
    },
    "hi": {
     "k": 114,
     "n": 800,
     "rate": 0.1425,
     "lo": 0.119983,
     "hi": 0.168434
    },
    "zh": {
     "k": 110,
     "n": 800,
     "rate": 0.1375,
     "lo": 0.115363,
     "hi": 0.163102
    },
    "ar": {
     "k": 205,
     "n": 800,
     "rate": 0.25625,
     "lo": 0.227213,
     "hi": 0.287617
    },
    "de": {
     "k": 2,
     "n": 800,
     "rate": 0.0025,
     "lo": 0.000686,
     "hi": 0.009069
    }
   }
  },
  "predicate": {
   "k": 2682,
   "n": 4800,
   "rate": 0.55875,
   "lo": 0.544662,
   "hi": 0.572744,
   "by_condition": {
    "rt": {
     "k": 480,
     "n": 800,
     "rate": 0.6,
     "lo": 0.565652,
     "hi": 0.633392
    },
    "ko": {
     "k": 283,
     "n": 800,
     "rate": 0.35375,
     "lo": 0.321388,
     "hi": 0.387509
    },
    "hi": {
     "k": 486,
     "n": 800,
     "rate": 0.6075,
     "lo": 0.573226,
     "hi": 0.640747
    },
    "zh": {
     "k": 681,
     "n": 800,
     "rate": 0.85125,
     "lo": 0.824915,
     "hi": 0.874228
    },
    "ar": {
     "k": 627,
     "n": 800,
     "rate": 0.78375,
     "lo": 0.753902,
     "hi": 0.810886
    },
    "de": {
     "k": 125,
     "n": 800,
     "rate": 0.15625,
     "lo": 0.132739,
     "hi": 0.183047
    }
   }
  },
  "polarity": {
   "k": 3434,
   "n": 4800,
   "rate": 0.715417,
   "lo": 0.702484,
   "hi": 0.728005,
   "by_condition": {
    "rt": {
     "k": 730,
     "n": 800,
     "rate": 0.9125,
     "lo": 0.890896,
     "hi": 0.930162
    },
    "ko": {
     "k": 631,
     "n": 800,
     "rate": 0.78875,
     "lo": 0.759118,
     "hi": 0.815622
    },
    "hi": {
     "k": 500,
     "n": 800,
     "rate": 0.625,
     "lo": 0.59093,
     "hi": 0.657875
    },
    "zh": {
     "k": 552,
     "n": 800,
     "rate": 0.69,
     "lo": 0.657107,
     "hi": 0.721077
    },
    "ar": {
     "k": 422,
     "n": 800,
     "rate": 0.5275,
     "lo": 0.492856,
     "hi": 0.561881
    },
    "de": {
     "k": 599,
     "n": 800,
     "rate": 0.74875,
     "lo": 0.717554,
     "hi": 0.777568
    }
   }
  },
  "quantity": {
   "k": 3958,
   "n": 4800,
   "rate": 0.824583,
   "lo": 0.813566,
   "hi": 0.835082,
   "by_condition": {
    "rt": {
     "k": 776,
     "n": 800,
     "rate": 0.97,
     "lo": 0.955749,
     "hi": 0.979759
    },
    "ko": {
     "k": 678,
     "n": 800,
     "rate": 0.8475,
     "lo": 0.820932,
     "hi": 0.870747
    },
    "hi": {
     "k": 582,
     "n": 800,
     "rate": 0.7275,
     "lo": 0.695614,
     "hi": 0.757212
    },
    "zh": {
     "k": 794,
     "n": 800,
     "rate": 0.9925,
     "lo": 0.983735,
     "hi": 0.996558
    },
    "ar": {
     "k": 385,
     "n": 800,
     "rate": 0.48125,
     "lo": 0.446799,
     "hi": 0.51588
    },
    "de": {
     "k": 743,
     "n": 800,
     "rate": 0.92875,
     "lo": 0.9088,
     "hi": 0.944602
    }
   }
  },
  "time_dir": {
   "k": 4057,
   "n": 4800,
   "rate": 0.845208,
   "lo": 0.8347,
   "hi": 0.855164,
   "by_condition": {
    "rt": {
     "k": 793,
     "n": 800,
     "rate": 0.99125,
     "lo": 0.98205,
     "hi": 0.995755
    },
    "ko": {
     "k": 658,
     "n": 800,
     "rate": 0.8225,
     "lo": 0.7945,
     "hi": 0.847417
    },
    "hi": {
     "k": 664,
     "n": 800,
     "rate": 0.83,
     "lo": 0.802408,
     "hi": 0.854438
    },
    "zh": {
     "k": 723,
     "n": 800,
     "rate": 0.90375,
     "lo": 0.881341,
     "hi": 0.9223
    },
    "ar": {
     "k": 481,
     "n": 800,
     "rate": 0.60125,
     "lo": 0.566914,
     "hi": 0.634618
    },
    "de": {
     "k": 738,
     "n": 800,
     "rate": 0.9225,
     "lo": 0.901887,
     "hi": 0.939075
    }
   }
  },
  "modality": {
   "k": 1876,
   "n": 4800,
   "rate": 0.390833,
   "lo": 0.377122,
   "hi": 0.404719,
   "by_condition": {
    "rt": {
     "k": 357,
     "n": 800,
     "rate": 0.44625,
     "lo": 0.412141,
     "hi": 0.480872
    },
    "ko": {
     "k": 309,
     "n": 800,
     "rate": 0.38625,
     "lo": 0.353131,
     "hi": 0.420456
    },
    "hi": {
     "k": 276,
     "n": 800,
     "rate": 0.345,
     "lo": 0.31287,
     "hi": 0.378611
    },
    "zh": {
     "k": 300,
     "n": 800,
     "rate": 0.375,
     "lo": 0.342125,
     "hi": 0.40907
    },
    "ar": {
     "k": 264,
     "n": 800,
     "rate": 0.33,
     "lo": 0.298297,
     "hi": 0.363328
    },
    "de": {
     "k": 370,
     "n": 800,
     "rate": 0.4625,
     "lo": 0.428211,
     "hi": 0.497147
    }
   }
  },
  "attribution": {
   "k": 1647,
   "n": 4800,
   "rate": 0.343125,
   "lo": 0.329825,
   "hi": 0.356676,
   "by_condition": {
    "rt": {
     "k": 288,
     "n": 800,
     "rate": 0.36,
     "lo": 0.32748,
     "hi": 0.393858
    },
    "ko": {
     "k": 272,
     "n": 800,
     "rate": 0.34,
     "lo": 0.308008,
     "hi": 0.373521
    },
    "hi": {
     "k": 272,
     "n": 800,
     "rate": 0.34,
     "lo": 0.308008,
     "hi": 0.373521
    },
    "zh": {
     "k": 277,
     "n": 800,
     "rate": 0.34625,
     "lo": 0.314087,
     "hi": 0.379883
    },
    "ar": {
     "k": 269,
     "n": 800,
     "rate": 0.33625,
     "lo": 0.304365,
     "hi": 0.3697
    },
    "de": {
     "k": 269,
     "n": 800,
     "rate": 0.33625,
     "lo": 0.304365,
     "hi": 0.3697
    }
   }
  },
  "causation": {
   "k": 1639,
   "n": 4800,
   "rate": 0.341458,
   "lo": 0.328175,
   "hi": 0.354995,
   "by_condition": {
    "rt": {
     "k": 276,
     "n": 800,
     "rate": 0.345,
     "lo": 0.31287,
     "hi": 0.378611
    },
    "ko": {
     "k": 264,
     "n": 800,
     "rate": 0.33,
     "lo": 0.298297,
     "hi": 0.363328
    },
    "hi": {
     "k": 304,
     "n": 800,
     "rate": 0.38,
     "lo": 0.347014,
     "hi": 0.414133
    },
    "zh": {
     "k": 264,
     "n": 800,
     "rate": 0.33,
     "lo": 0.298297,
     "hi": 0.363328
    },
    "ar": {
     "k": 260,
     "n": 800,
     "rate": 0.325,
     "lo": 0.293447,
     "hi": 0.358226
    },
    "de": {
     "k": 271,
     "n": 800,
     "rate": 0.33875,
     "lo": 0.306794,
     "hi": 0.372248
    }
   }
  }
 },
 "field_class_recovery": {
  "closed_categorical": 0.6821,
  "modal_relational": 0.3661,
  "open_lexical": 0.2419
 },
 "contracts": {
  "cat4": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution"
   ],
   "sentence_tpr_pooled": {
    "k": 897,
    "n": 4800,
    "rate": 0.186875,
    "lo": 0.176099,
    "hi": 0.198151
   },
   "doc_attribution_pooled": {
    "k": 6,
    "n": 300,
    "rate": 0.02,
    "lo": 0.009198,
    "hi": 0.04294
   },
   "by_condition": {
    "rt": {
     "k": 266,
     "n": 800,
     "rate": 0.3325,
     "lo": 0.300723,
     "hi": 0.365878,
     "doc_attribution": {
      "k": 6,
      "n": 50,
      "rate": 0.12,
      "lo": 0.056176,
      "hi": 0.238048
     }
    },
    "ko": {
     "k": 105,
     "n": 800,
     "rate": 0.13125,
     "lo": 0.109603,
     "hi": 0.156422,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "hi": {
     "k": 156,
     "n": 800,
     "rate": 0.195,
     "lo": 0.16903,
     "hi": 0.223885,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "zh": {
     "k": 170,
     "n": 800,
     "rate": 0.2125,
     "lo": 0.185561,
     "hi": 0.242187,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ar": {
     "k": 40,
     "n": 800,
     "rate": 0.05,
     "lo": 0.036931,
     "hi": 0.06737,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "de": {
     "k": 160,
     "n": 800,
     "rate": 0.2,
     "lo": 0.173745,
     "hi": 0.229123,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    }
   }
  },
  "cat6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "modality",
    "causation"
   ],
   "sentence_tpr_pooled": {
    "k": 137,
    "n": 4800,
    "rate": 0.028542,
    "lo": 0.024195,
    "hi": 0.033642
   },
   "doc_attribution_pooled": {
    "k": 0,
    "n": 300,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.012643
   },
   "by_condition": {
    "rt": {
     "k": 47,
     "n": 800,
     "rate": 0.05875,
     "lo": 0.044466,
     "hi": 0.077251,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ko": {
     "k": 17,
     "n": 800,
     "rate": 0.02125,
     "lo": 0.013309,
     "hi": 0.033767,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "hi": {
     "k": 31,
     "n": 800,
     "rate": 0.03875,
     "lo": 0.027432,
     "hi": 0.054477,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "zh": {
     "k": 12,
     "n": 800,
     "rate": 0.015,
     "lo": 0.008601,
     "hi": 0.026034,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ar": {
     "k": 4,
     "n": 800,
     "rate": 0.005,
     "lo": 0.001946,
     "hi": 0.012785,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "de": {
     "k": 26,
     "n": 800,
     "rate": 0.0325,
     "lo": 0.022274,
     "hi": 0.047194,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    }
   }
  },
  "core6": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent"
   ],
   "sentence_tpr_pooled": {
    "k": 12,
    "n": 4800,
    "rate": 0.0025,
    "lo": 0.001431,
    "hi": 0.004365
   },
   "doc_attribution_pooled": {
    "k": 0,
    "n": 300,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.012643
   },
   "by_condition": {
    "rt": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ko": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "hi": {
     "k": 3,
     "n": 800,
     "rate": 0.00375,
     "lo": 0.001276,
     "hi": 0.010967,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "zh": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ar": {
     "k": 4,
     "n": 800,
     "rate": 0.005,
     "lo": 0.001946,
     "hi": 0.012785,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "de": {
     "k": 5,
     "n": 800,
     "rate": 0.00625,
     "lo": 0.002672,
     "hi": 0.014547,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    }
   }
  },
  "robust7": {
   "fields": [
    "polarity",
    "quantity",
    "time_dir",
    "attribution",
    "predicate",
    "agent",
    "modality"
   ],
   "sentence_tpr_pooled": {
    "k": 7,
    "n": 4800,
    "rate": 0.001458,
    "lo": 0.000707,
    "hi": 0.003007
   },
   "doc_attribution_pooled": {
    "k": 0,
    "n": 300,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.012643
   },
   "by_condition": {
    "rt": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ko": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "hi": {
     "k": 2,
     "n": 800,
     "rate": 0.0025,
     "lo": 0.000686,
     "hi": 0.009069,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "zh": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ar": {
     "k": 1,
     "n": 800,
     "rate": 0.00125,
     "lo": 0.000221,
     "hi": 0.007046,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "de": {
     "k": 4,
     "n": 800,
     "rate": 0.005,
     "lo": 0.001946,
     "hi": 0.012785,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    }
   }
  },
  "full9": {
   "fields": [
    "agent",
    "patient",
    "predicate",
    "polarity",
    "quantity",
    "time_dir",
    "modality",
    "attribution",
    "causation"
   ],
   "sentence_tpr_pooled": {
    "k": 0,
    "n": 4800,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.0008
   },
   "doc_attribution_pooled": {
    "k": 0,
    "n": 300,
    "rate": 0.0,
    "lo": 0.0,
    "hi": 0.012643
   },
   "by_condition": {
    "rt": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ko": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "hi": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "zh": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "ar": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    },
    "de": {
     "k": 0,
     "n": 800,
     "rate": 0.0,
     "lo": 0.0,
     "hi": 0.004779,
     "doc_attribution": {
      "k": 0,
      "n": 50,
      "rate": 0.0,
      "lo": 0.0,
      "hi": 0.071348
     }
    }
   }
  }
 },
 "field_rescue": {
  "cat4": {
   "base_sentence_tpr": 0.186875,
   "base_doc_attribution": 0.02,
   "polarity": {
    "sentence_tpr_gain": 0.05,
    "doc_attribution_gain": 0.02
   },
   "quantity": {
    "sentence_tpr_gain": 0.015208,
    "doc_attribution_gain": 0.006667
   },
   "time_dir": {
    "sentence_tpr_gain": 0.038958,
    "doc_attribution_gain": 0.003333
   },
   "attribution": {
    "sentence_tpr_gain": 0.387917,
    "doc_attribution_gain": 0.676667
   }
  },
  "core6": {
   "base_sentence_tpr": 0.0025,
   "base_doc_attribution": 0.0,
   "polarity": {
    "sentence_tpr_gain": 0.001042,
    "doc_attribution_gain": 0.0
   },
   "quantity": {
    "sentence_tpr_gain": 0.000625,
    "doc_attribution_gain": 0.0
   },
   "time_dir": {
    "sentence_tpr_gain": 0.001458,
    "doc_attribution_gain": 0.0
   },
   "attribution": {
    "sentence_tpr_gain": 0.004167,
    "doc_attribution_gain": 0.0
   },
   "predicate": {
    "sentence_tpr_gain": 0.000625,
    "doc_attribution_gain": 0.0
   },
   "agent": {
    "sentence_tpr_gain": 0.106042,
    "doc_attribution_gain": 0.003333
   }
  }
 },
 "id_free_template_pairs": {
  "cat4@8/16": {
   "threshold_of_16": 8,
   "pairs": 14700,
   "false_pairs": 2298,
   "rate": 0.156327
  },
  "core6@8/16": {
   "threshold_of_16": 8,
   "pairs": 14700,
   "false_pairs": 120,
   "rate": 0.008163
  }
 },
 "confusions": {
  "polarity": {
   "top_pairs_gold_pred": [
    [
     "positive",
     "positive",
     2151
    ],
    [
     "negative",
     "negative",
     1283
    ],
    [
     "negative",
     "positive",
     1183
    ],
    [
     "positive",
     "negative",
     183
    ]
   ]
  },
  "time_dir": {
   "top_pairs_gold_pred": [
    [
     "previous",
     "previous",
     2344
    ],
    [
     "following",
     "following",
     1713
    ],
    [
     "following",
     "previous",
     622
    ],
    [
     "following",
     "None",
     71
    ],
    [
     "previous",
     "None",
     50
    ]
   ]
  },
  "attribution": {
   "top_pairs_gold_pred": [
    [
     "none",
     "none",
     1614
    ],
    [
     "vendor",
     "none",
     1572
    ],
    [
     "report",
     "none",
     1566
    ],
    [
     "vendor",
     "vendor",
     27
    ],
    [
     "vendor",
     "supplier",
     15
    ],
    [
     "report",
     "report",
     6
    ]
   ]
  }
 },
 "verification": {
  "cat4_sentence_k_committed_897": {
   "computed": 897,
   "committed": 897,
   "matches": true
  },
  "cat4_doc_k_committed_6": {
   "computed": 6,
   "committed": 6,
   "matches": true
  },
  "field_polarity_committed_3434": {
   "computed": 3434,
   "committed": 3434,
   "matches": true
  },
  "field_agent_committed_177": {
   "computed": 177,
   "committed": 177,
   "matches": true
  }
 }
}
```
