
import pandas as pd
from pathlib import Path

from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score


#menentukan lokasi data
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"


#membaca dataset
def load_buyer_data():
    buyers = pd.read_csv(DATA_DIR / "buyers_clean.csv")
    requests = pd.read_csv(DATA_DIR / "buyer_requests_clean.csv")
    interactions = pd.read_csv(DATA_DIR / "interactions_clean.csv")

    return buyers, requests, interactions


#membuat fitur permintaan buyer
def create_request_features(requests):
    request_data = requests.copy()

    request_data["needed_kg"] = pd.to_numeric(
        request_data["needed_kg"], errors="coerce"
    )

    request_data["min_grade_rank"] = pd.to_numeric(
        request_data["min_grade_rank"], errors="coerce"
    )

    request_data["delivery_required_flag"] = pd.to_numeric(
        request_data["delivery_required_flag"], errors="coerce"
    )

    request_data["repeat_order_potential"] = (
        request_data["repeat_order_potential"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map({"ya": 1, "tidak": 0})
    )

    request_features = request_data.groupby("buyer_id").agg(
        request_count=("request_id", "count"),
        avg_needed_kg=("needed_kg", "mean"),
        avg_min_grade=("min_grade_rank", "mean"),
        delivery_rate=("delivery_required_flag", "mean"),
        repeat_order_avg=("repeat_order_potential", "mean")
    ).reset_index()

    return request_features


#membuat fitur interaksi buyer
def create_interaction_features(interactions, requests):
    interaction_data = interactions.merge(
        requests[["request_id", "buyer_id"]],
        on="request_id",
        how="left"
    )

    interaction_data["outcome_status"] = (
        interaction_data["outcome_status"]
        .astype("string")
        .str.strip()
        .str.lower()
    )

    interaction_data["quality_rating"] = pd.to_numeric(
        interaction_data["quality_rating"], errors="coerce"
    )

    interaction_features = interaction_data.groupby("buyer_id").agg(
        interaction_count=("interaction_id", "count"),
        deal_rate=("outcome_status", lambda x: (x == "deal_selesai").mean()),
        price_rejection_rate=("outcome_status", lambda x: (x == "tidak_cocok_harga").mean()),
        quality_rejection_rate=("outcome_status", lambda x: (x == "ditolak_mutu").mean()),
        logistics_cancel_rate=("outcome_status", lambda x: (x == "batal_logistik").mean()),
        avg_quality_rating=("quality_rating", "mean")
    ).reset_index()

    return interaction_features


#menggabungkan seluruh fitur buyer
def create_buyer_features(buyers, requests, interactions):
    request_features = create_request_features(requests)

    interaction_features = create_interaction_features(
        interactions, requests
    )

    buyer_features = buyers.merge(
        request_features,
        on="buyer_id",
        how="left"
    )

    buyer_features = buyer_features.merge(
        interaction_features,
        on="buyer_id",
        how="left"
    )

    numeric_columns = [
        "request_count",
        "avg_needed_kg",
        "avg_min_grade",
        "delivery_rate",
        "repeat_order_avg",
        "interaction_count",
        "deal_rate",
        "price_rejection_rate",
        "quality_rejection_rate",
        "logistics_cancel_rate",
        "avg_quality_rating"
    ]

    buyer_features[numeric_columns] = (
        buyer_features[numeric_columns].fillna(0)
    )

    buyer_features["payment_term_days"] = pd.to_numeric(
        buyer_features["payment_term_days"],
        errors="coerce"
    ).fillna(0)

    return buyer_features


#menyiapkan fitur clustering
def prepare_features(buyer_features):
    numeric_features = [
        "request_count",
        "avg_needed_kg",
        "avg_min_grade",
        "delivery_rate",
        "repeat_order_avg",
        "interaction_count",
        "deal_rate",
        "price_rejection_rate",
        "quality_rejection_rate",
        "logistics_cancel_rate",
        "avg_quality_rating",
        "payment_term_days"
    ]

    categorical_features = buyer_features[
        ["buyer_type", "quality_strictness"]
    ].copy()

    categorical_encoded = pd.get_dummies(
        categorical_features,
        columns=["buyer_type", "quality_strictness"],
        dtype=int
    )

    expected_columns = [
        "buyer_type_Grosir",
        "buyer_type_Pasar Induk",
        "buyer_type_Restoran/Katering",
        "buyer_type_UMKM Olahan",
        "quality_strictness_Rendah",
        "quality_strictness_Sedang",
        "quality_strictness_Tinggi"
    ]

    categorical_encoded = categorical_encoded.reindex(
        columns=expected_columns,
        fill_value=0
    )

    X = pd.concat(
        [
            buyer_features[numeric_features].reset_index(drop=True),
            categorical_encoded.reset_index(drop=True)
        ],
        axis=1
    )

    X = X.fillna(0)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    X_scaled = pd.DataFrame(
        X_scaled,
        columns=X.columns,
        index=buyer_features.index
    )

    return X_scaled, scaler


#melakukan clustering dengan kmeans
def perform_clustering(X_scaled):
    kmeans = KMeans(
        n_clusters=6,
        random_state=42,
        n_init=10
    )

    cluster = kmeans.fit_predict(X_scaled)

    silhouette = silhouette_score(X_scaled, cluster)

    return cluster, kmeans, silhouette


#melakukan reduksi dimensi dengan pca
def perform_pca(X_scaled):
    pca = PCA(n_components=2)
    pca_result = pca.fit_transform(X_scaled)

    return pca_result, pca


# Strategi berdasarkan nama segmen (dipetakan dinamis dari centroid cluster)
LABEL_STRATEGIES = {
    "Buyer Volume Besar": (
        "Prioritaskan kesiapan stok dalam jumlah besar. Tawarkan harga grosir "
        "atau negosiasi harga agar sesuai dengan anggaran buyer."
    ),
    "Buyer Potensial": (
        "Pertahankan hubungan dengan buyer. Jaga konsistensi kualitas dan "
        "tawarkan produk yang sesuai dengan kebutuhan permintaannya."
    ),
    "Buyer Sensitif Harga": (
        "Berikan informasi harga secara transparan. Tawarkan beberapa pilihan "
        "harga dan kualitas agar buyer dapat memilih sesuai anggarannya."
    ),
    "Buyer Selektif Kualitas": (
        "Pastikan kualitas produk sesuai standar buyer. Berikan informasi grade "
        "secara jelas dan lakukan pemeriksaan kualitas sebelum pengiriman."
    ),
    "Buyer Belum Aktif": (
        "Lakukan pendekatan awal kepada buyer. Tawarkan informasi produk dan "
        "tanyakan kebutuhan jumlah, harga, serta kualitas."
    ),
    "Buyer Berpotensi Repeat Order": (
        "Pertahankan hubungan jangka panjang dengan buyer. Prioritaskan ketersediaan "
        "stok dan tawarkan program pembelian berulang."
    ),
}


def assign_cluster_profiles(buyer_features):
    """Petakan ID cluster K-Means ke label & strategi berdasarkan karakteristik centroid."""
    stats = buyer_features.groupby("cluster").agg(
        avg_request=("request_count", "mean"),
        avg_qty=("avg_needed_kg", "mean"),
        avg_deal=("deal_rate", "mean"),
        avg_repeat=("repeat_order_avg", "mean"),
        avg_grade=("avg_min_grade", "mean"),
        avg_price_rej=("price_rejection_rate", "mean"),
    )

    remaining = set(stats.index.tolist())
    label_map = {}

    def pick(label, col, ascending=False):
        if not remaining:
            return
        sub = stats.loc[list(remaining), col].fillna(0.0)
        chosen = sub.idxmin() if ascending else sub.idxmax()
        label_map[chosen] = label
        remaining.remove(chosen)

    pick("Buyer Belum Aktif", "avg_request", ascending=True)
    pick("Buyer Volume Besar", "avg_qty", ascending=False)
    pick("Buyer Berpotensi Repeat Order", "avg_repeat", ascending=False)
    pick("Buyer Selektif Kualitas", "avg_grade", ascending=False)
    pick("Buyer Sensitif Harga", "avg_price_rej", ascending=False)
    for cid in sorted(remaining):
        label_map[cid] = "Buyer Potensial"

    strategy_map = {
        cid: LABEL_STRATEGIES.get(lbl, LABEL_STRATEGIES["Buyer Potensial"])
        for cid, lbl in label_map.items()
    }
    return label_map, strategy_map


#membuat ringkasan cluster
def create_cluster_summary(buyer_features, label_map, strategy_map):
    cluster_summary = buyer_features.groupby("cluster").agg(
        buyer_count=("buyer_id", "count"),
        avg_request=("request_count", "mean"),
        avg_quantity=("avg_needed_kg", "mean"),
        avg_deal_rate=("deal_rate", "mean"),
        avg_repeat_order=("repeat_order_avg", "mean")
    ).reset_index()

    cluster_summary["cluster_label"] = (
        cluster_summary["cluster"].map(label_map)
    )

    cluster_summary["recommended_strategy"] = (
        cluster_summary["cluster"].map(strategy_map)
    )

    return cluster_summary[
        [
            "cluster",
            "cluster_label",
            "recommended_strategy",
            "buyer_count",
            "avg_request",
            "avg_quantity",
            "avg_deal_rate",
            "avg_repeat_order"
        ]
    ]


#menjalankan buyer segmentation
def get_buyer_segments():
    buyers, requests, interactions = load_buyer_data()

    buyer_features = create_buyer_features(
        buyers, requests, interactions
    )

    X_scaled, scaler = prepare_features(buyer_features)

    cluster, kmeans, silhouette = perform_clustering(X_scaled)

    buyer_features["cluster"] = cluster

    pca_result, pca = perform_pca(X_scaled)

    buyer_features["PC1"] = pca_result[:, 0]
    buyer_features["PC2"] = pca_result[:, 1]

    label_map, strategy_map = assign_cluster_profiles(buyer_features)

    buyer_features["cluster_label"] = (
        buyer_features["cluster"].map(label_map)
    )

    buyer_features["recommended_strategy"] = (
        buyer_features["cluster"].map(strategy_map)
    )

    cluster_summary = create_cluster_summary(buyer_features, label_map, strategy_map)

    return {
        "buyer_segments_df": buyer_features,
        "cluster_summary_df": cluster_summary,
        "silhouette_score": silhouette,
        "pca_explained_variance": pca.explained_variance_ratio_
    }


#menjalankan program dan menyimpan hasil
if __name__ == "__main__":
    result = get_buyer_segments()

    buyer_segments_df = result["buyer_segments_df"]
    cluster_summary_df = result["cluster_summary_df"]

    print("\nHASIL BUYER SEGMENTATION")

    print("\nJumlah buyer:")
    print(len(buyer_segments_df))

    print("\nDistribusi cluster:")
    print(buyer_segments_df["cluster"].value_counts().sort_index())

    print("\nCluster summary:")
    print(cluster_summary_df.to_string(index=False))

    print("\nPreview buyer segments:")
    print(
        buyer_segments_df[
            ["buyer_id", "cluster", "cluster_label", "PC1", "PC2"]
        ].head()
    )

    print("\nSilhouette Score:")
    print(round(result["silhouette_score"], 4))

    print("\nPCA Explained Variance:")
    print(result["pca_explained_variance"])

    buyer_segments_df.to_csv(
        DATA_DIR / "buyer_segments.csv",
        index=False
    )

    cluster_summary_df.to_csv(
        DATA_DIR / "cluster_summary.csv",
        index=False
    )

    print("\nFile berhasil disimpan!")
