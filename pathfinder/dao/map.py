import networkx as nx
import osmnx as ox


class NetworkXGraphDAO:

    REPO_ID = "HBNU-NLP/InstructOSM"

    def __init__(
        self,
        city: str = "new_york",
        filename: str | None = None,
        graph: nx.Graph | None = None,
        scale: str | None = None,
        revision: str | None = None,
    ):
        # The bundled local graphs do not need the Hugging Face client. Load it
        # only when a remote graph listing or download is requested.
        self.api = None
        self.city = city

        if graph is not None:
            self.graph = graph
        else:
            # Optional expanded New York support; defaults preserve the original loader behavior.
            if filename is not None and scale is not None:
                raise ValueError("Specify either filename or scale, not both")

            if filename is None:
                graph_files = self.list_graphs(city, scale=scale, revision=revision)

                if not graph_files:
                    scale_description = f" at scale {scale}" if scale else ""
                    raise ValueError(f"No GraphML files found for {city}{scale_description}")

                filename = graph_files[0]

            self.graph = self._load_graph(filename, revision=revision)

    def list_graphs(
        self,
        city: str,
        scale: str | None = None,
        revision: str | None = None,
    ) -> list[str]:
        if self.api is None:
            try:
                from huggingface_hub import HfApi
            except ModuleNotFoundError as exc:
                raise ImportError(
                    "Remote graph loading requires the 'huggingface-hub' package"
                ) from exc
            self.api = HfApi()

        files = self.api.list_repo_files(
            repo_id=self.REPO_ID,
            repo_type="dataset",
            revision=revision,
        )

        return [
            filename
            for filename in files
            if filename.startswith(f"maps/{city}/")
            and filename.endswith(".graphml")
            and (scale is None or filename.startswith(f"maps/{city}/{scale}/"))
        ]

    def _load_graph(self, filename: str, revision: str | None = None) -> nx.MultiDiGraph:
        try:
            from huggingface_hub import hf_hub_download
        except ModuleNotFoundError as exc:
            raise ImportError(
                "Remote graph loading requires the 'huggingface-hub' package"
            ) from exc

        path = hf_hub_download(
            repo_id=self.REPO_ID,
            filename=filename,
            repo_type="dataset",
            revision=revision,
        )

        return ox.load_graphml(path)

    def get_graph(self) -> nx.Graph:
        return self.graph
