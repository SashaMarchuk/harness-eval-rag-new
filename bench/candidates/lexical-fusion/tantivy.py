from lexical_search import Adapter as Search

PACKAGES = {"tantivy": "tantivy==0.27.0"}


class Adapter(Search):
    def build_lexical(self, index, documents):
        import tantivy

        builder = tantivy.SchemaBuilder()
        builder.add_text_field("body", tokenizer_name="words")
        builder.add_text_field("key", stored=True, tokenizer_name="raw")
        self.schema = builder.build()
        folder = index / "tantivy"
        folder.mkdir()
        self.index = tantivy.Index(self.schema, path=str(folder))
        analyzer = tantivy.TextAnalyzerBuilder(tantivy.Tokenizer.whitespace()).build()
        self.index.register_tokenizer("words", analyzer)
        writer = self.index.writer(num_threads=1)
        for key, tokens in sorted(documents.items()):
            writer.add_document(tantivy.Document(body=" ".join(tokens), key=key))
        writer.commit()
        writer.wait_merging_threads()
        self.index.reload()

    def lexical_scores(self, terms):
        import tantivy

        if not terms or not self.candidates:
            return {}
        clauses = [
            (tantivy.Occur.Should, tantivy.Query.term_query(self.schema, "body", term))
            for term in dict.fromkeys(terms)
        ]
        searcher = self.index.searcher()
        hits = searcher.search(tantivy.Query.boolean_query(clauses), limit=len(self.candidates))
        return {searcher.doc(address).get_first("key"): score for score, address in hits.hits if score > 0}
