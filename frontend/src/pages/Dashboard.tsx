import { useEffect, useState } from "react";
import { FileText, MessageSquare, Activity, Clock, Loader2 } from "lucide-react";
import { StatsCard } from "@/components/dashboard/StatsCard";
import { RecentActivity } from "@/components/dashboard/RecentActivity";
import { motion } from "framer-motion";
import { getStats, checkHealth } from "@/services/api";
import { useToast } from "@/hooks/use-toast";

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const { toast } = useToast();

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsData, healthData] = await Promise.all([
          getStats(),
          checkHealth(),
        ]);
        setStats(statsData.stats);
        setHealth(healthData);
      } catch (error: any) {
        toast({
          title: "Error loading dashboard",
          description: error.message,
          variant: "destructive",
        });
      } finally {
        setLoading(false);
      }
    };

    fetchData();
    // Refresh every 30 seconds
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, [toast]);

  if (loading) {
    return (
      <div className="container mx-auto px-6 py-8 flex items-center justify-center min-h-[60vh]">
        <div className="text-center">
          <Loader2 className="w-12 h-12 animate-spin mx-auto mb-4 text-primary" />
          <p className="text-muted-foreground">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-6 py-8">
      {/* Hero Section */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="mb-12"
      >
        <h1 className="text-4xl md:text-5xl font-bold mb-4 bg-gradient-primary bg-clip-text text-transparent">
          Welcome to QuantumLedger
        </h1>
        <p className="text-lg text-muted-foreground max-w-2xl">
          Enterprise-grade document intelligence powered by advanced RAG technology.
          Upload, search, and interact with your documents using AI.
        </p>
      </motion.div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-12">
        <StatsCard
          title="Total Files"
          value={stats?.total_files?.toString() || "0"}
          change={`${stats?.files_by_status?.completed || 0} completed`}
          icon={FileText}
          trend="neutral"
          delay={0.1}
        />
        <StatsCard
          title="Total Embeddings"
          value={stats?.total_embeddings?.toString() || "0"}
          change={`${stats?.avg_chunks_per_file || 0} avg per file`}
          icon={MessageSquare}
          trend="up"
          delay={0.2}
        />
        <StatsCard
          title="System Health"
          value={health?.status === "healthy" ? "Healthy" : "Degraded"}
          change={health?.database === "connected" ? "Database connected" : "Database issue"}
          icon={Activity}
          trend={health?.status === "healthy" ? "up" : "down"}
          delay={0.3}
        />
        <StatsCard
          title="Processing"
          value={stats?.files_by_status?.processing?.toString() || "0"}
          change={`${stats?.files_by_status?.failed || 0} failed`}
          icon={Clock}
          trend="neutral"
          delay={0.4}
        />
      </div>

      {/* Recent Activity */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.5 }}
      >
        <RecentActivity />
      </motion.div>
    </div>
  );
}
