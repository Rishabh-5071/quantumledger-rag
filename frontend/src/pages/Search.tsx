import { useState } from "react";
import { Search as SearchIcon, Filter, FileText, Loader2 } from "lucide-react";
import { motion } from "framer-motion";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { searchDocuments } from "@/services/api";
import { useToast } from "@/hooks/use-toast";

interface SearchResult {
  id: string;
  filename: string;
  file_type: string;
  text: string;
  similarity_score: number;
  metadata?: any;
}

export default function Search() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);
  const { toast } = useToast();

  const handleSearch = async () => {
    if (!query.trim()) {
      toast({
        title: "Empty query",
        description: "Please enter a search term",
        variant: "destructive",
      });
      return;
    }

    setIsSearching(true);
    setHasSearched(true);

    try {
      const response = await searchDocuments(query, 10, 0.5);
      
      if (response.success && response.results) {
        setResults(response.results);
        if (response.results.length === 0) {
          toast({
            title: "No results",
            description: "Try a different search term or upload more documents",
          });
        }
      } else {
        throw new Error(response.error || "Search failed");
      }
    } catch (error: any) {
      toast({
        title: "Search error",
        description: error.message,
        variant: "destructive",
      });
      setResults([]);
    } finally {
      setIsSearching(false);
    }
  };

  const getFileTypeColor = (type: string) => {
    if (type?.includes("pdf")) return "bg-red-500/10 text-red-500";
    if (type?.includes("docx") || type?.includes("doc")) return "bg-blue-500/10 text-blue-500";
    if (type?.includes("txt")) return "bg-green-500/10 text-green-500";
    return "bg-gray-500/10 text-gray-500";
  };

  return (
    <div className="container mx-auto px-6 py-8 max-w-5xl">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <h1 className="text-3xl font-bold mb-2">Search Documents</h1>
        <p className="text-muted-foreground mb-8">
          Find specific information across all your documents
        </p>

        {/* Search Bar */}
        <div className="glass rounded-xl p-6 mb-8">
          <div className="flex gap-3 mb-4">
            <div className="relative flex-1">
              <SearchIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-muted-foreground" />
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyPress={(e) => e.key === "Enter" && !isSearching && handleSearch()}
                placeholder="Search across all documents..."
                className="pl-10 bg-muted border-border/50"
                disabled={isSearching}
              />
            </div>
            <Button
              onClick={handleSearch}
              disabled={isSearching || !query.trim()}
              className="bg-gradient-primary hover:opacity-90"
            >
              {isSearching ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                "Search"
              )}
            </Button>
            <Button variant="outline" size="icon">
              <Filter className="w-4 h-4" />
            </Button>
          </div>
          <div className="flex gap-2">
            <Badge variant="secondary">All Types</Badge>
            <Badge variant="outline">Recent</Badge>
          </div>
        </div>

        {/* Results */}
        {isSearching && (
          <div className="flex items-center justify-center py-12">
            <div className="text-center">
              <Loader2 className="w-12 h-12 animate-spin mx-auto mb-4 text-primary" />
              <p className="text-muted-foreground">Searching documents...</p>
            </div>
          </div>
        )}

        {!isSearching && hasSearched && results.length === 0 && (
          <div className="text-center py-12">
            <FileText className="w-16 h-16 mx-auto mb-4 text-muted-foreground opacity-50" />
            <p className="text-lg font-medium mb-2">No results found</p>
            <p className="text-muted-foreground">
              Try different keywords or upload more documents
            </p>
          </div>
        )}

        {!isSearching && results.length > 0 && (
          <div className="space-y-4">
            <h2 className="text-lg font-semibold mb-4">
              {results.length} Result{results.length !== 1 ? "s" : ""}
            </h2>
            {results.map((result, index) => (
              <motion.div
                key={result.id || index}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, delay: index * 0.1 }}
                className="glass rounded-xl p-6 hover:shadow-card transition-all duration-300"
              >
                <div className="flex items-start gap-4">
                  <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                    <FileText className="w-5 h-5 text-primary" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-2 flex-wrap">
                      <h3 className="font-semibold truncate">
                        {result.filename || "Unknown File"}
                      </h3>
                      {result.file_type && (
                        <Badge
                          variant="outline"
                          className={`text-xs ${getFileTypeColor(result.file_type)}`}
                        >
                          {result.file_type.split("/").pop()?.toUpperCase() || "FILE"}
                        </Badge>
                      )}
                      <div className="ml-auto px-2 py-1 rounded bg-accent/10 text-accent text-xs font-medium">
                        {Math.round((result.similarity_score || 0) * 100)}% match
                      </div>
                    </div>
                    <p className="text-sm text-muted-foreground mb-3 line-clamp-3">
                      {result.text || "No preview available"}
                    </p>
                    {result.metadata?.page_number && (
                      <div className="flex items-center gap-4 text-xs text-muted-foreground">
                        <span>Page {result.metadata.page_number}</span>
                      </div>
                    )}
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        )}
      </motion.div>
    </div>
  );
}
