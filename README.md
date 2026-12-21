<p align="center">
  <samp>
    <b>Yeyuan Yang</b> · 杨晔塬<br />
    ML systems · distributed training · GPU / AI infra<br />
    UESTC (Class of 2028), Chengdu · Open to ML Systems / AI Infra roles · <a href="mailto:2776079516@qq.com">email</a>
  </samp>
</p>

<br />

### Merged Upstream

- **NVIDIA-NeMo / Automodel** — Diffusion context parallel (`cp_ring_degree=2`) ([#5413](https://github.com/NVIDIA-NeMo/Automodel/pull/5413)) · Nemotron-v3 block checkpointing without EP ([#4834](https://github.com/NVIDIA-NeMo/Automodel/pull/4834))
- **TencentCloud / CubeSandbox** — Extensible Go scheduler plugin framework & scheduling-quality evaluation ([#1619](https://github.com/TencentCloud/CubeSandbox/pull/1619))

### In Review

- **huggingface / diffusers** — Fix `TemplatedRingAttention.backward` unpack under activation checkpointing ([#15688](https://github.com/huggingface/diffusers/pull/15688))
- **verl-project / verl** — `sharded_p2p` checkpoint engine for SGLang 1.0 ([#9173](https://github.com/verl-project/verl/pull/9173))
- **NVIDIA / Megatron-LM** — MFSDP DP-outer/inner all-gather overlap ([#9539](https://github.com/NVIDIA/Megatron-LM/pull/9539)) · MoE FP32 router-weight combine ([#10144](https://github.com/NVIDIA/Megatron-LM/pull/10144)) · File-backed optimizer checkpointing ([#10207](https://github.com/NVIDIA/Megatron-LM/pull/10207))
- **NVIDIA-NeMo / Automodel & RL** — Megatron-FSDP `MeshContext` refactor ([#5383](https://github.com/NVIDIA-NeMo/Automodel/pull/5383)) · FSDP2 activation CPU offload ([#5325](https://github.com/NVIDIA-NeMo/RL/pull/5325)) · Pinned-buffer optimizer offload ([#5311](https://github.com/NVIDIA-NeMo/RL/pull/5311)) · Worker GC freeze ([#5303](https://github.com/NVIDIA-NeMo/RL/pull/5303))
- **InfiniTensor / InfiniCore & InfiniLM** — FP8 (E4M3) blockwise GEMM & paged-attention KV cache ([InfiniCore #1568](https://github.com/InfiniTensor/InfiniCore/pull/1568), [InfiniLM #586](https://github.com/InfiniTensor/InfiniLM/pull/586)) · Fused `rms_norm_rope` CUDA op ([InfiniCore #1567](https://github.com/InfiniTensor/InfiniCore/pull/1567)) · Qwen3 offline inference ([InfiniLM #585](https://github.com/InfiniTensor/InfiniLM/pull/585))

### Infra Tools

- **[cuda-graph-manager](https://github.com/shsaihdsaiudh/cuda-graph-manager)** — Workload-aware CUDA Graph manager for vLLM (62% less graph VRAM at parity decode latency)
- **[py-trace-diff](https://github.com/shsaihdsaiudh/py-trace-diff)** — Zero-dependency structural Python call-chain diff & synced dual timeline for PyTorch / Perfetto traces

<br />

<p align="center">
  <samp>
    <sub>Python · C++ · CUDA · Go · PyTorch · Megatron-LM · FSDP2 · vLLM · SGLang · verl · Diffusers</sub>
  </samp>
</p>
