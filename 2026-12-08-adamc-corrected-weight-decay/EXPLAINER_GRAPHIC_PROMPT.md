# Explainer Graphic Prompt (for image generators)

Use this prompt to generate the required premise explainer:

```
Clean educational explainer diagram titled "AdamW Gradient Norm Spike: Weight Decay + Schedule Interaction". Three clear horizontal panels stacked vertically on a light background.

Top panel "Background": simple icons showing Learning Rate Schedule (cosine curve decaying) next to Weight Decay (arrow shrinking weights), with text "Effective decay = η_t × λ".

Middle panel "The Issue on Normalized Layers": scale-invariant layer diagram, weights vector and perpendicular gradient, equation ||g|| ∝ 1/||w||, arrow showing "as η decays → equilibrium ratio rises → gradient norms spike late in training".

Bottom panel "AdamC Fix + Results": side-by-side comparison, AdamW line rising late vs AdamC flat line, small table with numbers Final grad 1.48 vs 1.22, "Scale λ by η_t / η_max".

Professional flat design, blue/orange accents, minimal text, readable labels, scientific illustration style, 16:9.
```

## Process rule (permanent for daily experiments)
Every daily liked-tweet deep-dive must produce at least one explainer graphic that covers:
1. Background / premise of the source tweet
2. The core technical issue or mechanism
3. Results or the proposed fix

This makes the experiment shareable and self-explanatory on X without requiring the reader to open the paper first.
