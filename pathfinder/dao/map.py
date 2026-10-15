from huggingface_hub import HfApi, hf_hub_download
import networkx as nx
import osmnx as ox


class NetworkXGraphDAO:

    REPO_ID = "HBNU-NLP/InstructOSM"

    def __init__(self, city: str = "new_york", filename: str | None = None, graph: nx.Graph | None = None):
        self.api = HfApi()
        self.city = city

        if graph is not None:
            self.graph = graph
        else:
            if filename is None:
                graph_files = self.list_graphs(city)

                if not graph_files:
                    raise ValueError(
                        f"No GraphML files found for {city}"
                    )

                filename = graph_files[0]

            self.graph = self._load_graph(filename)

    def list_graphs(self, city: str) -> list[str]:
        files = self.api.list_repo_files(
            repo_id=self.REPO_ID,
            repo_type="dataset"
        )

        return [
            filename
            for filename in files
            if filename.startswith(f"maps/{city}/")
            and filename.endswith(".graphml")
        ]

    def _load_graph(self, filename: str) -> nx.MultiDiGraph:
        path = hf_hub_download(
            repo_id=self.REPO_ID,
            filename=filename,
            repo_type="dataset"
        )

        return ox.load_graphml(path)

    def get_graph(self) -> nx.Graph:
        return self.graph
