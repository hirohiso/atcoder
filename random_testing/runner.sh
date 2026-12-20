#!/usr/bin/env bash
#
# Main.java と Naive.java を生成済み入力で突き合わせる。
#
#   ./runner.sh              # 入力生成 -> コンパイル -> 全ケース比較
#   ./runner.sh -n 500       # 500 ケースで実行
#   ./runner.sh --skip-gen   # cases/ の既存入力をそのまま使う
#   ./runner.sh --seed 42    # 生成を再現可能にする
#   ./runner.sh --all        # 最初の不一致で止めずに最後まで実行
#   ./runner.sh --timeout 5  # 1 実行あたりの制限秒数（既定 10 秒）
#   ./runner.sh --preview -n 3  # ファイルを変更せず入力を確認
#
# 出力が食い違ったケースは failures/ に入力・両者の出力を残す。
# コンパイル・実行は JDK 24（build.gradle の toolchain と同じ）を使う。
# 変えるときは JAVA_VERSION=25 ./runner.sh のように指定する。

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
readonly SCRIPT_DIR PROJECT_ROOT
readonly SRC_DIR="${PROJECT_ROOT}/src/main/java"
readonly CLASSES_DIR="${PROJECT_ROOT}/out/production/classes"
readonly CASES_DIR="${SCRIPT_DIR}/cases"
readonly FAILURES_DIR="${SCRIPT_DIR}/failures"

# 比較対象。Naive は Main.java 内の FastScanner を使うため両方まとめてコンパイルする。
readonly SOURCES=("${SRC_DIR}/Main.java" "${SRC_DIR}/Naive.java")
# 比較する 2 クラス。環境変数で差し替えられる（例: FAST_CLASS=Naive で自己一致確認）
readonly FAST_CLASS="${FAST_CLASS:-Main}"
readonly NAIVE_CLASS="${NAIVE_CLASS:-Naive}"

# 使う JDK のメジャーバージョン。build.gradle の toolchain と揃えている。
readonly JAVA_VERSION="${JAVA_VERSION:-24}"

generator_args=()
preview=false
skip_gen=false
stop_on_first=true
timeout_sec=10
timeout_cmd=""
work_dir=""
javac_bin="javac"
java_bin="java"

cleanup() {
    if [[ -n "${work_dir}" ]]; then
        rm -rf "${work_dir}"
    fi
}
trap cleanup EXIT

# 冒頭のコメントブロック（シバン以降）をそのままヘルプとして表示する
usage() {
    awk 'NR > 1 { if ($0 !~ /^#/) exit; sub(/^# ?/, ""); print }' "${BASH_SOURCE[0]}"
    echo
    echo "生成用の引数もそのまま指定できます（-o / --out-dir は main.py 専用）。"
    (cd "${SCRIPT_DIR}" && uv run --quiet main.py --help)
}

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --skip-gen) skip_gen=true; shift ;;
            --all)      stop_on_first=false; shift ;;
            --timeout)
                if [[ $# -lt 2 || ! "$2" =~ ^[0-9]+([.][0-9]+)?$ ]]; then
                    echo "--timeout には秒数を指定してください" >&2
                    exit 2
                fi
                timeout_sec="$2"; shift 2 ;;
            -h|--help)  usage; exit 0 ;;
            -o*|--out-dir|--out-dir=*)
                echo "runner.sh の入力先は cases/ 固定です。出力先の指定には main.py を使ってください" >&2
                exit 2 ;;
            --preview)  preview=true; generator_args+=("$1"); shift ;;
            *)          generator_args+=("$1"); shift ;;
        esac
    done
    if [[ "${skip_gen}" == true && ${#generator_args[@]} -gt 0 ]]; then
        echo "--skip-gen と入力生成用の引数は併用できません" >&2
        exit 2
    fi
    generator_args+=(--out-dir "${CASES_DIR}")
}

# JAVA_VERSION の JDK を探して javac / java のパスを決める。
# 見つからない、またはバージョンが食い違う場合は黙って別バージョンで
# コンパイルしないようエラーで止める。
resolve_jdk() {
    local home=""
    if [[ -x /usr/libexec/java_home ]]; then
        home="$(/usr/libexec/java_home -v "${JAVA_VERSION}" 2>/dev/null || true)"
    fi
    if [[ -z "${home}" && -n "${JAVA_HOME:-}" ]]; then
        home="${JAVA_HOME}"
    fi
    if [[ -n "${home}" ]]; then
        javac_bin="${home}/bin/javac"
        java_bin="${home}/bin/java"
    fi

    local actual
    actual="$("${javac_bin}" -version 2>&1 | awk '{print $2}' | cut -d. -f1)"
    if [[ "${actual}" != "${JAVA_VERSION}" ]]; then
        echo "エラー: JDK ${JAVA_VERSION} が見つかりません（javac は ${actual:-不明}）。" >&2
        echo "       利用可能な JDK: /usr/libexec/java_home -V" >&2
        echo "       別バージョンで動かすなら JAVA_VERSION=25 ./runner.sh のように指定する。" >&2
        exit 1
    fi
    echo "==> JDK ${JAVA_VERSION} を使用: ${javac_bin}"
}

# タイムアウト用コマンドを決める（macOS では coreutils の gtimeout）
resolve_timeout_cmd() {
    if command -v gtimeout >/dev/null 2>&1; then
        timeout_cmd="gtimeout"
    elif command -v timeout >/dev/null 2>&1; then
        timeout_cmd="timeout"
    else
        timeout_cmd=""
        echo "警告: timeout コマンドが無いため時間制限なしで実行します" >&2
    fi
}

generate_inputs() {
    (cd "${SCRIPT_DIR}" && uv run --quiet main.py "${generator_args[@]}")
}

compile_sources() {
    echo "==> コンパイル中 -> ${CLASSES_DIR}"
    mkdir -p "${CLASSES_DIR}"
    "${javac_bin}" -encoding UTF-8 -d "${CLASSES_DIR}" "${SOURCES[@]}"
}

# 指定クラスを入力ファイルで実行し、標準出力を出力ファイルへ書き出す。
# 標準エラー（デバッグ出力）は捨てる。
run_class() {
    local class_name="$1" input="$2" output="$3"
    if [[ -n "${timeout_cmd}" ]]; then
        ATCODER=1 "${timeout_cmd}" "${timeout_sec}" \
            "${java_bin}" -cp "${CLASSES_DIR}" "${class_name}" <"${input}" >"${output}" 2>/dev/null
    else
        ATCODER=1 "${java_bin}" -cp "${CLASSES_DIR}" "${class_name}" <"${input}" >"${output}" 2>/dev/null
    fi
}

report_failure() {
    local name="$1" input="$2" expected="$3" actual="$4" status="$5"
    echo "==> 不一致: ${name} (${status})"
    echo "--- 入力 ---"
    cat "${input}"
    echo "--- ${NAIVE_CLASS} (期待値) ---"
    cat "${expected}"
    echo "--- ${FAST_CLASS} (実際) ---"
    cat "${actual}"
    echo

    cp "${input}" "${FAILURES_DIR}/${name}.in"
    cp "${expected}" "${FAILURES_DIR}/${name}.expected"
    cp "${actual}" "${FAILURES_DIR}/${name}.actual"
}

# 1 ケース実行して一致すれば 0、不一致・異常終了なら 1 を返す。
check_case() {
    local input="$1" work_dir="$2"
    local name expected actual status
    name="$(basename "${input}" .txt)"
    expected="${work_dir}/${name}.expected"
    actual="${work_dir}/${name}.actual"

    status=""
    run_class "${NAIVE_CLASS}" "${input}" "${expected}" || status="${NAIVE_CLASS} が異常終了"
    run_class "${FAST_CLASS}" "${input}" "${actual}" || status="${FAST_CLASS} が異常終了"

    if [[ -z "${status}" ]] && diff -q "${expected}" "${actual}" >/dev/null; then
        return 0
    fi

    report_failure "${name}" "${input}" "${expected}" "${actual}" "${status:-出力が異なります}"
    return 1
}

main() {
    parse_args "$@"
    if [[ "${preview}" == true ]]; then
        generate_inputs
        return
    fi
    resolve_jdk
    resolve_timeout_cmd

    if [[ "${skip_gen}" == false ]]; then
        generate_inputs
    fi
    compile_sources

    rm -rf "${FAILURES_DIR}"
    mkdir -p "${FAILURES_DIR}"

    work_dir="$(mktemp -d)"

    echo "==> 比較中"
    local total=0 failed=0
    shopt -s nullglob
    for input in "${CASES_DIR}"/*.txt; do
        total=$((total + 1))
        if ! check_case "${input}" "${work_dir}"; then
            failed=$((failed + 1))
            if [[ "${stop_on_first}" == true ]]; then
                break
            fi
        fi
    done
    shopt -u nullglob

    if [[ "${total}" -eq 0 ]]; then
        echo "テストケースがありません: ${CASES_DIR}" >&2
        return 1
    fi

    if [[ "${failed}" -eq 0 ]]; then
        echo "==> 全 ${total} ケース一致"
        return 0
    fi

    echo "==> ${total} ケース中 ${failed} ケース不一致（詳細は ${FAILURES_DIR}）"
    return 1
}

main "$@"
