<p align="center">
  <img src="./assets/header.svg" width="100%" alt="Yeyuan Yang — AI systems, developer tools, and GPU computing" />
</p>

<p align="center">
  <a href="mailto:2776079516@qq.com">Email</a>
  &nbsp;·&nbsp;
  <a href="https://www.uestc.edu.cn/">UESTC</a>
  &nbsp;·&nbsp;
  Chengdu, China
</p>

<br />

## Build useful systems. Learn the hard parts.

I'm **Yeyuan Yang**, an Information and Communication Engineering student at UESTC. I work on **ML systems**, **GPU computing**, and **developer tools** — from distributed training and LLM inference to profiling and workflow tooling.

<table>
  <tr>
    <td width="33%" valign="top">
      <sub>NOW / 01</sub><br />
      <strong>Distributed training &amp; RL</strong><br />
      <sub>Contributing to Megatron-LM and NeMo on MoE, FSDP2/MFSDP overlap, offloading, and checkpointing.</sub>
    </td>
    <td width="33%" valign="top">
      <sub>NOW / 02</sub><br />
      <strong>LLM inference &amp; GPU systems</strong><br />
      <sub>Working on CUDA graphs, FP8 kernels, KV-cache efficiency, and PyTorch trace analysis.</sub>
    </td>
    <td width="34%" valign="top">
      <sub>NOW / 03</sub><br />
      <strong>Developer tools</strong><br />
      <sub>Shipping focused, zero-bloat tools that make performance debugging and agent workflows clearer.</sub>
    </td>
  </tr>
</table>

## Selected work

<table>
  <tr>
    <td width="50%" valign="top">
      <sub>01 / GPU SYSTEMS</sub>
      <h3><a href="https://github.com/shsaihdsaiudh/cuda-graph-manager">Graph Tuner ↗</a></h3>
      <p>Workload-aware CUDA graph capture set selector for vLLM, cutting graph memory by 62% under a fixed VRAM budget at comparable decode latency.</p>
      <p><code>Python</code> <code>vLLM</code> <code>CUDA</code></p>
    </td>
    <td width="50%" valign="top">
      <sub>02 / TRACE PROFILING</sub>
      <h3><a href="https://github.com/shsaihdsaiudh/py-trace-diff">py-trace-diff ↗</a></h3>
      <p>VS Code-style structural Python call-chain diff and synchronized dual-view timeline for Perfetto and PyTorch Profiler traces, with zero external dependencies.</p>
      <p><code>Python</code> <code>PyTorch</code> <code>Perfetto</code></p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <sub>03 / LOCAL-FIRST DEVTOOLS</sub>
      <h3><a href="https://github.com/shsaihdsaiudh/project-tracter">Project Tracker ↗</a></h3>
      <p>Local-first multi-project context tracker for coding-agent sessions with one-click AI daily notes for Obsidian.</p>
      <p><code>TypeScript</code> <code>Local-first</code> <code>AI</code></p>
    </td>
    <td width="50%" valign="top">
      <sub>04 / FULL-STACK PRODUCT</sub>
      <h3><a href="https://github.com/shsaihdsaiudh/interview">Interview ↗</a></h3>
      <p>Campus mock-interview matching platform built end-to-end with Go, React, and PostgreSQL.</p>
      <p><code>Go</code> <code>React</code> <code>PostgreSQL</code></p>
    </td>
  </tr>
</table>

## Open-source contributions

| Project | Highlights | PRs | Status |
|---|---|---|---|
| **NVIDIA-NeMo / Automodel** | Nemotron-v3 block checkpointing without expert parallelism | [#4834](https://github.com/NVIDIA-NeMo/Automodel/pull/4834) | Merged |
| **TencentCloud / CubeSandbox** | Extensible scheduler plugin system & evaluation; Claude Code integration guide | [#1619](https://github.com/TencentCloud/CubeSandbox/pull/1619), [#765](https://github.com/TencentCloud/CubeSandbox/pull/765) | Merged |
| **AIDotNet / OpenDeepWiki** | Nested `.env` loading and stale wiki model binding fix | [#384](https://github.com/AIDotNet/OpenDeepWiki/pull/384) | Merged |
| **NVIDIA / Megatron-LM** | MFSDP all-gather overlap, MoE FP32 combine router weights, file-backed optimizer checkpointing | [#9539](https://github.com/NVIDIA/Megatron-LM/pull/9539), [#10144](https://github.com/NVIDIA/Megatron-LM/pull/10144), [#10207](https://github.com/NVIDIA/Megatron-LM/pull/10207) | In review |
| **NVIDIA-NeMo / RL** | FSDP2 activation CPU offload, Megatron pinned-buffer optimizer offload & GC freeze | [#5325](https://github.com/NVIDIA-NeMo/RL/pull/5325), [#5311](https://github.com/NVIDIA-NeMo/RL/pull/5311), [#5303](https://github.com/NVIDIA-NeMo/RL/pull/5303) | In review |
| **InfiniTensor** | FP8 blockwise quantization & KV cache, fused `rms_norm_rope` kernel, Qwen3 inference | [InfiniCore#1568](https://github.com/InfiniTensor/InfiniCore/pull/1568), [InfiniLM#585](https://github.com/InfiniTensor/InfiniLM/pull/585) | In review |

## Working stack

`Python` &nbsp; `C++` &nbsp; `CUDA` &nbsp; `PyTorch` &nbsp; `Megatron-LM` &nbsp; `vLLM` &nbsp; `Go` &nbsp; `TypeScript` &nbsp; `Docker` &nbsp; `Linux`

---

<p align="center">
  <sub>Build in public. Keep the work useful.</sub>
</p>
