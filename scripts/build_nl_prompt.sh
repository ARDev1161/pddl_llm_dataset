#!/bin/sh
# Build robot_planner's nl_prompt (the exact nl_goal prompt, no ROS needed).
# usage: scripts/build_nl_prompt.sh /path/to/robot_planner [out=build/nl_prompt]
set -e
RP=${1:?path to robot_planner (branch feature/map-planning)}
OUT=${2:-build/nl_prompt}
mkdir -p "$(dirname "$OUT")"
cd "$RP"
g++ -std=c++17 -O2 -Iinclude src/nl/nl_prompt_tool.cpp src/nl/text.cpp src/nl/pddl.cpp src/nl/llm_types.cpp \
    src/nl/translator.cpp src/nl/talk.cpp src/problem_merge.cpp src/zones.cpp -o "$OLDPWD/$OUT"
echo "built $OUT"
