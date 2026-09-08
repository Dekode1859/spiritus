# Inference Providers

`InferenceProvider` is the neutral provider contract. It exposes model
descriptors, authentication state without credential material, and model
selection through `ModelSelectionPolicy`.

Provider implementations belong beside the selected runtime adapter. Provider
identity is orthogonal to runtime identity: an OpenCode runtime may route to
multiple providers, and a future Pi runtime may route to the same providers.
