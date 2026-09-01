# pseudo-CDK — ilustra la topología, no es production-ready
self.kb_small = opensearch.Domain(self, "Small",
    version=EngineVersion.OPENSEARCH_2_15,
    capacity=CapacityConfig(
        data_node_instance_type="r6g.large.search",
        data_nodes=3),
    ebs=EbsOptions(volume_size=100))

self.kb_med = opensearch.Domain(self, "Med",
    # idéntico, pero con k-NN habilitado y BM25 por defecto
    ...)

self.kb_large = bedrock.CfnKnowledgeBase(self, "Large",
    name="kb-large-1500",
    knowledge_base_configuration={
        "type": "VECTOR",
        "vectorKnowledgeBaseConfiguration": {
            "embeddingModelArn": titan_v2_arn,
            "chunkingConfiguration": {
                "chunkingStrategy": "FIXED_SIZE",
                "fixedSizeChunkingConfiguration": {
                    "maxTokens": 1500,
                    "overlapPercentage": 15  # ρ_overlap = 0.15, sweet spot
                }
            }
        }
    },
    storage_configuration={"type": "S3",
        "s3Configuration": {"bucketArn": corpus.bucket_arn}},
    data_sources=[...])  # S3 con metadata slice

self.orchestrator = stepfunctions.StateMachine(self, "Orchestrator",
    definition_body=DefinitionBody.from_chainable(
        Task(self.classify)              # Haiku → (k, granularidades[])
            .next(Map(self.fanout,        # N llamadas paralelas
                max_concurrency=3))
            .next(Task(self.dedup_rerank)) # Bedrock Rerank + DynamoDB parent
            .next(Task(self.llm_answer))   # Claude Sonnet
    ))

self.calibration = athena.CfnWorkGroup(self, "Cal",
    work_group_configuration={
        "resultConfiguration": {"outputLocation": f"s3://{cal.bucket}/"}})