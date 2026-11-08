# Manual retrieval check (k=5)

## Q: What is retrieval-augmented generation and how does it reduce hallucinations?

1. **What is Retrieval-Augmented Generation (RAG)?**  (score 0.771, https-cloud-google-com-use-cases-retrieval-augment-fe7b1f::000)
   RAG, which stands for Retrieval-Augmented Generation, is an AI framework that combines the strengths of traditional information retrieval systems (such as search and databases) with the capabilities of generative large language models (LLMs). By combining your data and world knowledge with LLM langu…

2. **What is Retrieval-Augmented Generation (RAG)?**  (score 0.737, https-cloud-google-com-use-cases-retrieval-augment-fe7b1f::001)
   searches perform better with a clear, focused query without misspellings; so prior to lookup, sophisticated search engines will transform a query and fix spelling mistakes. The retrieval mechanism in RAG is critically important. You need the best semantic search on top of a curated knowledge base to…

3. **Introduction to RAG**  (score 0.701, https-docs-llamaindex-ai-en-stable-understanding-r-113509::000)
   Introduction to RAG LLMs are trained on enormous bodies of data but they aren’t trained on your data. Retrieval-Augmented Generation (RAG) solves this problem by adding your data to the data LLMs already have access to. You will see references to RAG frequently in this documentation. Query engines, …

4. **Retrieval Augmented Generation (RAG) with Deep Agents - Docs by LangChain**  (score 0.700, https-python-langchain-com-docs-tutorials-rag-ef5f6d::000)
   One of the most powerful LLM-based applications are sophisticated question-answering (Q&A) chatbots which augment LLMs by providing it with inference-time access to a set of data. This might be private data, recent data, or data that is not part of the training data the LLM is trained on. These appl…

5. **Vertex AI RAG Engine: Build & deploy RAG implementations**  (score 0.676, https-cloud-google-com-blog-products-ai-machine-le-92f860::002)
   AI Search as a retriever: Vertex AI Search provides a solution for retrieving and managing data within your Vertex AI RAG applications. By using Vertex AI Search as your retrieval backend, you can improve performance, scalability, and ease of integration. - Enhanced performance and scalability: Vert…

## Q: What does Vertex AI RAG Engine do and when would I use it?

1. **Vertex AI RAG Engine: Build & deploy RAG implementations**  (score 0.840, https-cloud-google-com-blog-products-ai-machine-le-92f860::002)
   AI Search as a retriever: Vertex AI Search provides a solution for retrieving and managing data within your Vertex AI RAG applications. By using Vertex AI Search as your retrieval backend, you can improve performance, scalability, and ease of integration. - Enhanced performance and scalability: Vert…

2. **Vertex AI RAG Engine: Build & deploy RAG implementations**  (score 0.827, https-cloud-google-com-blog-products-ai-machine-le-92f860::000)
   Introducing Vertex AI RAG Engine: Scale your Vertex AI RAG pipeline with confidence Crispin Velez Global AI incubation, Google Lewis Liu Group Product Manager, Google Cloud Closing the gap between impressive model demos and real-world performance is crucial for successfully deploying generative AI f…

3. **Vertex AI RAG Engine: Build & deploy RAG implementations**  (score 0.822, https-cloud-google-com-blog-products-ai-machine-le-92f860::001)
   wide variety of use cases, from simple to complex, with high out-of-the-box quality, easiness to get started and minimum maintenance. - Connectors: A rapidly growing list of connectors helps you quickly connect to various data sources, including Cloud Storage, Google Drive, Jira, Slack, or local fil…

4. **RAG Engine on Gemini Enterprise Agent Platform overview**  (score 0.784, https-docs-cloud-google-com-gemini-enterprise-agen-7f4ba1::000)
   Gemini Enterprise Agent Platform Stay organized with collections Save and categorize content based on your preferences. Gemini Enterprise Agent Platform is our open and comprehensive platform that empowers businesses to rapidly build, scale, govern, and optimize enterprise-grade agents grounded in y…

5. **Vertex AI APIs for building search and RAG experiences**  (score 0.756, https-docs-cloud-google-com-generative-ai-app-buil-aa38fb::000)
   Overview of Agent Search Try it! Try this working demo of Agent Search, indexed on this documentation site. It retrieves search results and provides AI-generated answers based on the results. You can search with keywords or natural language queries. To get an AI-generated answer, ask a complete ques…

## Q: What task types can I set when generating text embeddings on Vertex AI?

1. **Text embeddings API | Gemini Enterprise Agent Platform**  (score 0.803, https-cloud-google-com-vertex-ai-docs-generative-a-11c043::000)
   The Text embeddings API converts textual data into numerical vectors. These vector representations are designed to capture the semantic meaning and context of the words they represent. Supported models You can get text embeddings by using the following models: | Model name | Description | Output Dim…

2. **Text embeddings API | Gemini Enterprise Agent Platform**  (score 0.797, https-cloud-google-com-vertex-ai-docs-generative-a-11c043::001)
   text is a query in a search or retrieval setting. Use RETRIEVAL_DOCUMENT for the document side. | | RETRIEVAL_DOCUMENT | Specifies the given text is a document in a search or retrieval setting. | | SEMANTIC_SIMILARITY | Specifies the given text is used for Semantic Textual Similarity (STS). | | CLAS…

3. **Get text embeddings | Gemini Enterprise Agent Platform**  (score 0.734, https-cloud-google-com-vertex-ai-docs-generative-a-75ab0d::003)
   } To send your request, choose one of these options: curl Save the request body in a file named request.json, and execute the following command: curl -X POST \ -H "Authorization: Bearer $(gcloud auth print-access-token)" \ -H "Content-Type: application/json; charset=utf-8" \ -d @request.json \ "http…

4. **Get text embeddings | Gemini Enterprise Agent Platform**  (score 0.721, https-cloud-google-com-vertex-ai-docs-generative-a-75ab0d::001)
   Google Cloud project. Roles required to select or create a project - Select a project: Selecting a project doesn't require a specific IAM role—you can select any project that you've been granted a role on. - Create a project: To create a project, you need the Project Creator role (roles/resourcemana…

5. **Get text embeddings | Gemini Enterprise Agent Platform**  (score 0.720, https-cloud-google-com-vertex-ai-docs-generative-a-75ab0d::002)
   # Replace the `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` values # with appropriate values for your project. export GOOGLE_CLOUD_PROJECT=GOOGLE_CLOUD_PROJECT export GOOGLE_CLOUD_LOCATION=global export GOOGLE_GENAI_USE_ENTERPRISE=True Node.js Install npm install @google/genai To learn more, se…

## Q: How does hybrid search combine dense and sparse embeddings?

1. **Hybrid search overview - Pinecone Docs**  (score 0.817, https-docs-pinecone-io-guides-search-hybrid-search-fc3ebe::000)
   Hybrid search combines a keyword signal with a semantic signal so your results benefit from both. Full-text search (BM25) and sparse-vector search match specific terms like product codes, error strings, and names. Semantic search (dense vectors) matches on meaning, so a query still finds an answer p…

2. **About hybrid search | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.798, https-cloud-google-com-vertex-ai-docs-vector-searc-931fee::001)
   Google Search. The service incorporated semantic search in 2015 with RankBrain model, in addition to its token-based keyword search algorithm. With the introduction of hybrid search, Google Search was able to improve the search quality significantly by addressing the two requirements: search by mean…

3. **About hybrid search | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.791, https-cloud-google-com-vertex-ai-docs-vector-searc-931fee::000)
   Vector Search supports hybrid search, a popular architecture pattern in information retrieval (IR) that combines both semantic search and keyword search (also called token-based search). With hybrid search, developers can take advantage of the best of the two approaches, effectively providing higher…

4. **About hybrid search | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.783, https-cloud-google-com-vertex-ai-docs-vector-searc-931fee::007)
   compared to trivial words, such as "The", "a" or "of", and counts how many times those signature words are used in the specified document. Each value of a sparse embedding represents a frequency of each word based on the counts. What is Reciprocal Rank Fusion? For merging the token-based and semanti…

5. **About hybrid search | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.747, https-cloud-google-com-vertex-ai-docs-vector-searc-931fee::004)
   contents_delta_uri = BUCKET_URI, dimensions = 768, approximate_neighbors_count = 10, ) To use the index, you need to create an index endpoint. It works as a server instance accepting query requests for your index. # create IndexEndpoint my_index_endpoint = aiplatform.MatchingEngineIndexEndpoint.crea…

## Q: How can I filter vector search results by metadata?

1. **Filter by metadata - Pinecone Docs**  (score 0.814, https-docs-pinecone-io-guides-search-filter-by-met-c25e39::000)
   Documents can carry metadata, key-value pairs that store related information. When you search, add a metadata filter to limit results to the documents that match it. Document indexes also support text-match filters on full-text fields. For a legacy vector index, see Query with a metadata filter. For…

2. **Filter vector matches | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.765, https-cloud-google-com-vertex-ai-docs-vector-searc-e1174e::000)
   In Vector Search, you can restrict vector matching searches to a subset of the index by using Boolean rules. Boolean predicates tell Vector Search which vectors in the index to ignore. On this page you'll learn about how filtering works, see examples, and ways to efficiently query your data based on…

3. **Vector Search Overview - Azure AI Search**  (score 0.737, https-learn-microsoft-com-en-us-azure-search-vecto-2908f4::001)
   more control over text translation, use the multi-language capabilities supported by Azure AI Search for nonvector content in hybrid search scenarios. - Filtered vector search. A query request can include a vector query and a filter expression. Filters apply to text and numeric fields. They're usefu…

4. **Filter vector matches | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.729, https-cloud-google-com-vertex-ai-docs-vector-searc-e1174e::002)
   see Input data format and structure. The following tabs show how to specify the namespaces and tokens associated with each input vector. JSON - For each vector's record, add a field called restricts, to contain an array of objects, each of which is a namespace. - Each object must have a field named …

5. **Filters | Weaviate Documentation**  (score 0.726, https-docs-weaviate-io-weaviate-search-filters-4bb5e7::011)
   // filterTime = '2022-06-10T00:00:00.00Z' result = await collectionWithDate.query.fetchObjects({ limit: 3, filters: jeopardy.filter.byProperty('some_date').greaterThan(filterTime), }) result.objects.forEach((object) => console.log(JSON.stringify(object.properties, null, 2)) ); // Note: In Go, months…

## Q: What information does Langfuse tracing capture for an LLM application?

1. **LLM Observability & Application Tracing (Open Source) - Langfuse**  (score 0.813, https-langfuse-com-docs-observability-5b51aa::000)
   AI Observability & Application Tracing Generative AI systems are inherently non-deterministic. Therefore, debugging your application without any observability tool is more like guesswork. Implementing comprehensive AI observability gives you the tools to understand what's happening inside your appli…

2. **LLM Observability & Application Tracing (Open Source) - Langfuse**  (score 0.792, https-langfuse-com-docs-observability-5b51aa::001)
   and custom logic — along with timing, inputs, outputs, and metadata. This gives you full visibility into what happened during each request, enabling debugging, performance optimization, and quality monitoring. How does Langfuse compare to other tracing solutions? Langfuse is purpose-built for LLM ap…

3. **Open Source AI Engineering Platform - Langfuse**  (score 0.782, https-langfuse-com-docs-4c494a::000)
   Langfuse Overview Langfuse is an open-source AI engineering platform (GitHub) that helps teams collaboratively debug, analyze, and iterate on their AI agent applications. All platform features are natively integrated to accelerate the development workflow. Langfuse is open, self-hostable, and extens…

4. **Get Started with LLM Tracing - Langfuse**  (score 0.771, https-langfuse-com-docs-observability-get-started-12f149::004)
   or if you want a clean, predictable place where tracing is always initialized first. Create an instrumentation.ts file, which sets up the collector that gathers data about each OpenAI call. The LangfuseSpanProcessor is the part that takes that collected data and sends it to your Langfuse project. Im…

5. **Get Started with LLM Tracing - Langfuse**  (score 0.767, https-langfuse-com-docs-observability-get-started-12f149::002)
   Langfuse Set up the OpenTelemetry SDK with the Langfuse span processor and register the Langfuse Vercel AI SDK telemetry integration once at application startup. Run AI SDK calls After telemetry is registered, AI SDK 7 emits telemetry by default. Use telemetry to set a function name, include selecte…

## Q: How can I evaluate the quality of LLM outputs with Langfuse?

1. **Evaluation of LLM Applications - Langfuse**  (score 0.801, https-langfuse-com-docs-evaluation-4720d8::000)
   Evaluation Overview Evals give you a repeatable check of your LLM application's behavior. You replace guesswork with data, and catch regressions before you ship a change. Evaluation runs across most of the AI engineering loop: you score live traces in production, turn interesting examples into datas…

2. **Open Source AI Engineering Platform - Langfuse**  (score 0.785, https-langfuse-com-docs-4c494a::003)
   the “Versions” tab. Instantly test your prompts in the playground. Prompts > movie-critic, version 3. Click “Playground” > “Fresh playground”, fill the variables criticlevel (expert) and movie (Dune: Part Two) in the Variables panel and click “Submit” to get the model's answer in Output. Link prompt…

3. **Open Source AI Engineering Platform - Langfuse**  (score 0.773, https-langfuse-com-docs-4c494a::004)
   within your application for step-wise evaluations. Evaluators > “New evaluator” > template “Classify Input Topic” (LLM-as-a-judge). Filter the sample observations to the support chatbot, map the {{input}} variable to payload.message under “Map variables to data”, run the judge on one sample to see i…

4. **Guides - Langfuse**  (score 0.755, https-langfuse-com-guides-7b7012::000)
   Guides End-to-end examples of how to use Langfuse: tutorials, runnable cookbooks, and video walkthroughs. Introduction to Langfuse If you are new to Langfuse, watch this walkthrough to get a thorough introduction to the Langfuse platform. Introduction to Langfuse Get an overview of the complete Lang…

5. **LLM Observability & Application Tracing (Open Source) - Langfuse**  (score 0.740, https-langfuse-com-docs-observability-5b51aa::000)
   AI Observability & Application Tracing Generative AI systems are inherently non-deterministic. Therefore, debugging your application without any observability tool is more like guesswork. Implementing comprehensive AI observability gives you the tools to understand what's happening inside your appli…

## Q: How do I create a collection and add documents in Chroma?

1. **Getting Started - Chroma Docs**  (score 0.793, https-docs-trychroma-com-docs-overview-getting-sta-998ac5::006)
   \"This is a document about oranges\"`})}),`\n`,_jsx(_components.span,{className:`line`,children:_jsx(_components.span,{style:{color:`#1F2328`,\"--shiki-dark\":`#D4D4D4`},children:` ],`})}),`\n`,_jsxs(_components.span,{className:`line`,children:[_jsx(_components.span,{style:{color:`#953800`,\"--shiki…

2. **Getting Started - Chroma Docs**  (score 0.788, https-docs-trychroma-com-docs-overview-getting-sta-998ac5::000)
   Give the following prompt to Claude Code, Cursor, Codex, or your favorite AI agent. It will quickly set you up with Chroma. In this directory create a new Python project with Chroma set up.Use a virtual environment.Write a small example that adds some data to a collection and queries it.Do not delet…

3. **Getting Started - Chroma Docs**  (score 0.769, https-docs-trychroma-com-docs-overview-getting-sta-998ac5::002)
   the user can see it.First, install `chromadb`.The project should be set up with Chroma Cloud. When you install `chromadb`,you get access to the Chroma CLI. You can run `chroma login` to authenticate.This will open a browser for authentication and save a connection profilelocally.You can also use `ch…

4. **Getting Started - Chroma Docs**  (score 0.767, https-docs-trychroma-com-docs-overview-getting-sta-998ac5::001)
   texts, and Chroma will return the n most similar results. It’s that easy! Python results = collection.query( query_texts=["This is a query document about hawaii"], # Chroma will embed this for you n_results=2 # how many results to return)print(results) If n_results is not provided, Chroma will retur…

5. **Getting Started - Chroma Docs**  (score 0.766, https-docs-trychroma-com-docs-overview-getting-sta-998ac5::005)
   the CloudClient can be instantiated`})}),`\n`,_jsx(_components.span,{className:`line`,children:_jsx(_components.span,{children:`with chromadb.CloudClient(api_key=os.getenv(\"CHROMA_API_KEY\"), ...).`})}),`\n`,_jsx(_components.span,{className:`line`,children:_jsx(_components.span,{})})]})})}),_jsx(Co…

## Q: What are the main stages of building a RAG application in LlamaIndex?

1. **Introduction to RAG**  (score 0.827, https-docs-llamaindex-ai-en-stable-understanding-r-113509::001)
   Nodes and Documents: A Document is a container around any data source - for instance, a PDF, an API output, or retrieve data from a database. A Node is the atomic unit of data in LlamaIndex and represents a “chunk” of a source Document. Nodes have metadata that relate them to the document they are i…

2. **Introduction to RAG**  (score 0.826, https-docs-llamaindex-ai-en-stable-understanding-r-113509::000)
   Introduction to RAG LLMs are trained on enormous bodies of data but they aren’t trained on your data. Retrieval-Augmented Generation (RAG) solves this problem by adding your data to the data LLMs already have access to. You will see references to RAG frequently in this documentation. Query engines, …

3. **Indexing**  (score 0.782, https-docs-llamaindex-ai-en-stable-module-guides-i-395533::000)
   An Index is a data structure that allows us to quickly retrieve relevant context for a user query. For LlamaIndex, it’s the core foundation for retrieval-augmented generation (RAG) use-cases. At a high-level, Indexes are built from Documents. They are used to build Query Engines and Chat Engines whi…

4. **High-Level Concepts**  (score 0.776, https-docs-llamaindex-ai-en-stable-getting-started-11125c::001)
   latest user message - The agent may invoke one or more tools to assist in the users request - If tools are used, the agent will then interpret the tool outputs and use them to inform the next action - Once the agent stops taking actions, it returns the final output to the user You can learn more abo…

5. **Retrieval Augmented Generation (RAG) with Deep Agents - Docs by LangChain**  (score 0.751, https-python-langchain-com-docs-tutorials-rag-ef5f6d::001)
   about a specific API that changed recently, and it answers from training data: often plausible, sometimes wrong, and never grounded in your source of truth. Even when documentation is available, you generally cannot just fit it all into the context window. You therefore must select only the passages…

## Q: How do I upsert vectors into a Pinecone index?

1. **Upsert data - Pinecone Docs**  (score 0.798, https-docs-pinecone-io-guides-data-upsert-data-e3eeb3::001)
   with the vector values. This example uses a field named embedding. - Optionally, other fields, which are stored as metadata. When you search the index, you can use metadata to filter search results. Upsert sparse vectors Upsert sparse vectors when your data is encoded by a learned sparse model, such…

2. **Upsert data - Pinecone Docs**  (score 0.783, https-docs-pinecone-io-guides-data-upsert-data-e3eeb3::000)
   This page shows you how to upsert documents into a namespace in a document index. Namespaces let you partition data within an index and are essential for implementing multitenancy when you need to isolate the data of each customer or user. If an ID already exists, upserting overwrites the entire doc…

3. **Index data overview - Pinecone Docs**  (score 0.720, https-docs-pinecone-io-guides-index-data-indexing--1ad8e1::002)
   such as text, images, and audio; sparse vectors capture keyword information. To turn your source data into vectors, you use an embedding model. You can either use Pinecone’s integrated embedding models to convert your data to vectors automatically, or use an external embedding model and bring your o…

4. **Index data overview - Pinecone Docs**  (score 0.704, https-docs-pinecone-io-guides-index-data-indexing--1ad8e1::001)
   see Dense vector. Learn more: Sparse-vector search A sparse vector represents tokens (or token-like features) and their weights, with the vast majority of dimensions zero. A query returns records that share the most weighted tokens with the query vector, which is called sparse-vector search. Sparse …

5. **Pinecone Database - Pinecone Docs**  (score 0.698, https-docs-pinecone-io-guides-get-started-overview-6d0cdc::000)
   Pinecone Database powers retrieval for AI agents and applications, including search, recommendations, and long-term memory. You build on one API, the Documents API. You write JSON documents with your own field names, and the index schema declares how each searchable field is indexed, whether for ful…

## Q: What is reranking and why does it improve search results?

1. **Rerank results - Pinecone Docs**  (score 0.796, https-docs-pinecone-io-guides-search-rerank-result-386dc1::000)
   Reranking is used as part of a two-stage vector retrieval process to improve the quality of results. You first query an index for a given number of relevant results, and then you send the query and results to a reranking model. The reranking model scores the results based on their semantic relevance…

2. **Search | Weaviate Documentation**  (score 0.738, https-docs-weaviate-io-weaviate-concepts-search-ba366f::004)
   you want to improve the quality of search results by applying a more complex model to a smaller subset of results. This may be necessary when the object set is very subtle or specific, such as in particular industries or use cases. For example, searches in legal, medical, or scientific literature ma…

3. **Search | Weaviate Documentation**  (score 0.735, https-docs-weaviate-io-weaviate-concepts-search-ba366f::003)
   So it would surface {"description": "small domestic black cat"} and {"description": "black bear"} towards the top. But it would also boost objects with "dog" in the description, such as {"description": "brown dog"}. This is because the vector search would find a high similarity between the query and…

4. **Rerank results - Pinecone Docs**  (score 0.725, https-docs-pinecone-io-guides-search-rerank-result-386dc1::012)
   { "id": "vec4", "text": "An apple a day keeps the doctor away, as the saying goes." }, "index": 3, "score": 0.007846239 }, { "document": { "id": "vec2", "text": "Many people enjoy eating apples as a healthy snack." }, "index": 1, "score": 0.0006563728 } ], "model": "bge-reranker-v2-m3", "usage": { "…

5. **Rerank results - Pinecone Docs**  (score 0.723, https-docs-pinecone-io-guides-search-rerank-result-386dc1::001)
   see the Rerank example notebook. Integrated reranking To rerank initial results as an integrated part of a query, without any extra steps, use the Search with text operation with thererank parameter, including the hosted reranking model you want to use, the number of reranked results to return, and …

## Q: How does Azure AI Search support vector search?

1. **Vector Search Overview - Azure AI Search**  (score 0.822, https-learn-microsoft-com-en-us-azure-search-vecto-2908f4::001)
   more control over text translation, use the multi-language capabilities supported by Azure AI Search for nonvector content in hybrid search scenarios. - Filtered vector search. A query request can include a vector query and a filter expression. Filters apply to text and numeric fields. They're usefu…

2. **Vector Search Overview - Azure AI Search**  (score 0.821, https-learn-microsoft-com-en-us-azure-search-vecto-2908f4::000)
   Note Access to this page requires authorization. You can try signing in or changing directories. Access to this page requires authorization. You can try changing directories. Note Azure AI Search is available through the Azure portal, REST APIs, and Azure SDKs. It also underpins Foundry IQ, the mana…

3. **Vector Search Overview - Azure AI Search**  (score 0.802, https-learn-microsoft-com-en-us-azure-search-vecto-2908f4::002)
   results than vector or keyword search alone. For hybrid search, both vector and nonvector content are ingested into the same index for queries that run simultaneously. Availability and pricing Vector search is available in all regions and on all tiers at no extra charge. However, generating embeddin…

4. **Vector Search | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.735, https-cloud-google-com-vertex-ai-docs-vector-searc-7a3c9d::005)
   SOAR: New algorithms for even faster Vector Search with ScaNN Google's SOAR algorithm improves Vector Search efficiency by introducing controlled redundancy, allowing faster searches with smaller indexes. SOAR assigns vectors to multiple clusters, creating "backup" search paths for improved performa…

5. **Vector Search | Gemini Enterprise Agent Platform | Google Cloud**  (score 0.719, https-cloud-google-com-vertex-ai-docs-vector-searc-7a3c9d::000)
   Vector Search is a powerful vector search engine built on groundbreaking technology developed by Google Research. Leveraging the ScaNN algorithm, Vector Search lets you build next-generation search and recommendation systems as well as generative AI applications. You can benefit from the very same r…
