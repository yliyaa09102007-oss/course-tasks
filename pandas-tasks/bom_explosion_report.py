from pathlib import Path
import pandas as pd


def load_bom(path: str | Path) -> pd.DataFrame:
    # Load and normalize the raw BoM Excel dataset (lowercase columns, trimmed strings, numeric quantities).
    df = pd.read_excel(path)
    df.columns = [col.strip().lower() for col in df.columns]

    str_cols = [
        "produced_material",
        "produced_material_production_type",
        "produced_material_release_type",
        "component_material",
        "component_material_production_type",
        "component_material_release_type",
        "plant_id",
    ]
    for col in str_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df.loc[df[col].isin(["", "nan", "None", "NULL"]), col] = pd.NA

    for key_col in ("year", "month"):
        if key_col in df.columns:
            df[key_col] = pd.to_numeric(df[key_col], errors="coerce").astype("Int64")

    for qty_col in ("produced_material_quantity", "component_material_quantity"):
        if qty_col in df.columns:
            cleaned = df[qty_col].astype(str).str.replace(",", "", regex=False).str.strip()
            df[qty_col] = pd.to_numeric(cleaned, errors="coerce")

    return df.drop_duplicates().reset_index(drop=True)


def explode_bom_vectorized(df: pd.DataFrame, max_depth: int = 20) -> pd.DataFrame:
    # Expand BoM hierarchies from FIN roots to leaf components using BFS-style pandas merges with cycle checks.
    keys = ["plant_id", "year", "month"]

    edges = df[df["produced_material_release_type"].isin(["FIN", "PROD"])].copy()

    roots = df[df["produced_material_release_type"] == "FIN"].copy()
    if roots.empty:
        return pd.DataFrame()

    current = roots.assign(
        fin_material_id=roots["produced_material"],
        fin_material_release_type=roots["produced_material_release_type"],
        fin_material_production_type=roots["produced_material_production_type"],
        fin_production_quantity=roots["produced_material_quantity"],
        prod_material_id=roots["produced_material"],
        prod_material_release_type=roots["produced_material_release_type"],
        prod_material_production_type=roots["produced_material_production_type"],
        prod_material_production_quantity=roots["produced_material_quantity"],
        component_id=roots["component_material"],
        component_consumption_quantity=roots["component_material_quantity"],
        _chain=(
            roots["produced_material"].astype(str)
            + "->"
            + roots["component_material"].astype(str)
        ),
    )

    right_cols = [
        col
        for col in [
            "plant_id",
            "year",
            "month",
            "produced_material",
            "produced_material_production_type",
            "produced_material_release_type",
            "produced_material_quantity",
            "component_material",
            "component_material_production_type",
            "component_material_release_type",
            "component_material_quantity",
        ]
        if col in edges.columns
    ]
    right_edges = edges[right_cols].rename(
        columns={
            "produced_material": "next_produced_material",
            "produced_material_production_type": "next_prod_production_type",
            "produced_material_release_type": "next_prod_release_type",
            "produced_material_quantity": "next_prod_quantity",
            "component_material": "next_component_material",
            "component_material_production_type": "next_component_production_type",
            "component_material_release_type": "next_component_release_type",
            "component_material_quantity": "next_component_quantity",
        }
    )

    collected = [current.copy()]

    for _step in range(max_depth):
        if current.empty:
            break

        carry_cols = [
            col
            for col in [
                "plant_id",
                "year",
                "month",
                "component_material",
                "fin_material_id",
                "fin_material_release_type",
                "fin_material_production_type",
                "fin_production_quantity",
                "_chain",
            ]
            if col in current.columns
        ]

        joined = current[carry_cols].merge(
            right_edges,
            left_on=keys + ["component_material"],
            right_on=keys + ["next_produced_material"],
            how="inner",
        )
        if joined.empty:
            break

        edge_pairs = (
            joined["component_material"].astype(str)
            + "->"
            + joined["next_component_material"].astype(str)
        )
        chains = joined["_chain"].astype(str).tolist()
        pairs = edge_pairs.tolist()
        not_cycle = [pair not in chain.split("|") for chain, pair in zip(chains, pairs)]
        joined = joined[not_cycle].copy()
        if joined.empty:
            break

        next_layer = joined.assign(
            produced_material=joined["component_material"],
            component_material=joined["next_component_material"],
            prod_material_id=joined["component_material"],
            prod_material_release_type=joined["next_prod_release_type"],
            prod_material_production_type=joined["next_prod_production_type"],
            prod_material_production_quantity=joined["next_prod_quantity"],
            component_id=joined["next_component_material"],
            component_material_release_type=joined["next_component_release_type"],
            component_material_production_type=joined["next_component_production_type"],
            component_consumption_quantity=joined["next_component_quantity"],
            _chain=joined["_chain"] + "|" + edge_pairs.loc[joined.index],
        )
        collected.append(next_layer)
        current = next_layer

    result = pd.concat(collected, ignore_index=True)

    output_cols = [
        "plant_id",
        "year",
        "month",
        "fin_material_id",
        "fin_material_release_type",
        "fin_material_production_type",
        "fin_production_quantity",
        "prod_material_id",
        "prod_material_release_type",
        "prod_material_production_type",
        "prod_material_production_quantity",
        "component_id",
        "component_material_release_type",
        "component_material_production_type",
        "component_consumption_quantity",
    ]
    existing_cols = [c for c in output_cols if c in result.columns]
    return result[existing_cols].drop_duplicates().reset_index(drop=True)


def aggregate_annual_report(
    exploded: pd.DataFrame,
    years: tuple[int, ...] = (2024, 2025),
) -> pd.DataFrame:
    # Filter exploded rows to target years and aggregate quantities into an annual report.
    if exploded.empty:
        return exploded

    df = exploded[exploded["year"].isin(years)].copy()

    group_cols = [
        col
        for col in [
            "plant_id",
            "year",
            "fin_material_id",
            "fin_material_release_type",
            "fin_material_production_type",
            "prod_material_id",
            "prod_material_release_type",
            "prod_material_production_type",
            "component_id",
            "component_material_release_type",
            "component_material_production_type",
        ]
        if col in df.columns
    ]

    qty_cols = [
        col
        for col in [
            "fin_production_quantity",
            "prod_material_production_quantity",
            "component_consumption_quantity",
        ]
        if col in df.columns
    ]

    if qty_cols:
        report = df.groupby(group_cols, dropna=False, as_index=False)[qty_cols].sum()
    else:
        report = df[group_cols].drop_duplicates().reset_index(drop=True)

    report.columns = [c.lower() for c in report.columns]
    sort_cols = [
        c
        for c in ["year", "plant_id", "fin_material_id", "prod_material_id", "component_id"]
        if c in report.columns
    ]
    if sort_cols:
        report = report.sort_values(sort_cols).reset_index(drop=True)
    return report


def run_bom_report(
    input_path: str | Path,
    output_path: str | Path = "bom_explosion_report.xlsx",
    years: tuple[int, ...] = (2024, 2025),
) -> pd.DataFrame:
    # Execute the full BoM pipeline (load, explode, aggregate) and export the report to XLSX or CSV.
    raw_df = load_bom(input_path)
    exploded_df = explode_bom_vectorized(raw_df)
    report_df = aggregate_annual_report(exploded_df, years=years)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() == ".csv":
        report_df.to_csv(out, index=False)
    else:
        report_df.to_excel(out, index=False)

    return report_df


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    report = run_bom_report(
        base_dir / "data" / "task_2_data_ex.xlsx",
        base_dir / "bom_explosion_report.xlsx",
    )
    print(report.head(20))