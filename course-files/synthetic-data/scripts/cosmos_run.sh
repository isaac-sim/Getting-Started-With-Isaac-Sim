#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (c) 2025-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Run one Cosmos Transfer request with Cosmos3-Nano-Sim-Transfer (lesson O3).
# usage: bash cosmos_run.sh edge_dusk      (or depth_dusk, seg_dusk, edge_midday)
# Needs the Cosmos Framework venv active, the three Hugging Face downloads from the lesson in the default cache,
# and ROOT/requests/<run>.json from cosmos_requests.py. The result lands in ROOT/generated/<run>.
set -e
RUN=${1:?usage: bash cosmos_run.sh RUN}
ROOT=${ROOT:-$HOME/o3}
FRAMEWORK=${FRAMEWORK:-$HOME/cosmos-framework}
cd "$FRAMEWORK"
unset PYTHONPATH COSMOS_DISTILLATION_IMPL
export COSMOS_INTERNAL=0 COSMOS_TRAINING=1 WANDB_MODE=disabled OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
SK=$FRAMEWORK/.agents/skills/cosmos3-nano-sim-transfer
HUB=$HOME/.cache/huggingface/hub
CK=$(ls -d $HUB/models--nvidia--Cosmos3-Nano-Sim-Transfer/snapshots/*)
TK=$(ls -d $HUB/models--nvidia--Cosmos3-Nano/snapshots/e59a*)/text_tokenizer
VAE=$(ls $HUB/models--Wan-AI--Wan2.2-TI2V-5B/snapshots/921d*/Wan2.2_VAE.pth)
python -m cosmos_framework.scripts.inference -i "$ROOT/requests/$RUN.json" -o "$ROOT/generated/$RUN" \
  --checkpoint-path "$CK" --config-file "$CK/config.json" --credential-path "" \
  --experiment-overrides model.config.tokenizer.bucket_name= model.config.tokenizer.object_store_credential_path_pretrained= \
    model.config.tokenizer.vae_path="$VAE" model.config.vlm_config.tokenizer.config_variant=hf \
    model.config.vlm_config.tokenizer.pretrained_model_name="$TK" model.config.vlm_config.pretrained_weights.enabled=False \
    model.config.teacher_forcing_frames_per_chunk=1 model.config.kv_cache_dtype=null \
  --defaults-file "$SK/inference/assets/sample_args.json" --autoregressive=True \
  --cp-size 1 --cfgp-size 1 --dp-shard-size 1 --dp-replicate-size 1 --seed 2025 --num-outputs 1 --max-num-seqs 1 \
  --num-steps 4 --guidance 1 --control-guidance 1 --kv-cache-inference-size 0 --attention-sink-size 0 \
  --no-use-torch-compile --no-use-cuda-graphs --no-condition-stream-encode --no-diffusion-cache \
  --prompt-upsampling=False --no-guardrails
