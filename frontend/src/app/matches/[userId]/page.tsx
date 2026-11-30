"use client";

import { useCallback, useEffect, useState, type ReactNode } from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Avatar } from "@/components/ui/avatar";
import { ArrowLeft, ArrowLeftRight, MapPin, Star, CalendarDays, Heart } from "lucide-react";
import { useParams } from "next/navigation";
import apiService, {
  assetUrl,
  errorMessage,
  itemImage,
  type Exchange,
  type ExchangeStatus,
  type Match,
} from "@/lib/api";
import { clearSession, useRequireSession } from "@/lib/session";
import { formatRating } from "@/lib/format";

interface TradeSide {
  name: string;
  image: string;
  category?: string;
}

interface TradePartner {
  name: string;
  avatar: string;
  rating: string;
  location?: string;
}

/** One trade card, in the same layout for new matches, open swaps and finished swaps. */
function TradeCard({
  badge,
  partner,
  giveLabel,
  give,
  getLabel,
  get,
  location,
  actions,
}: {
  badge: ReactNode;
  partner: TradePartner;
  giveLabel: string;
  give: TradeSide;
  getLabel: string;
  get: TradeSide;
  location?: string;
  actions?: ReactNode;
}) {
  return (
    <Card className="border-0 shadow-sm hover:shadow-md transition-shadow">
      <CardHeader className="pb-4">
        <div className="flex items-center justify-between">
          <Badge variant="secondary" className="flex items-center gap-1">
            {badge}
          </Badge>
          <div className="flex items-center gap-2">
            <Avatar
              src={partner.avatar}
              alt={partner.name}
              fallback={partner.name.charAt(0).toUpperCase()}
              className="h-8 w-8"
            />
            <div className="text-sm">
              <div className="flex items-center gap-2">
                <span className="font-medium text-slate-900">{partner.name}</span>
                <div className="flex items-center gap-1">
                  <Star className="h-3 w-3 text-yellow-500 fill-current" />
                  <span className="text-xs text-slate-600">{partner.rating}</span>
                </div>
              </div>
              {partner.location && (
                <div className="text-xs text-slate-500 flex items-center gap-1">
                  <MapPin className="h-3 w-3" />
                  <span>{partner.location}</span>
                </div>
              )}
            </div>
          </div>
        </div>
      </CardHeader>
      <CardContent className="p-6 pt-0">
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-4 items-center">
          {/* You Give */}
          <div className="sm:col-span-2">
            <div className="text-xs uppercase tracking-wide text-slate-500 mb-2">{giveLabel}</div>
            <div className="flex items-center gap-3">
              <img src={give.image} alt={give.name} className="h-16 w-16 rounded-lg object-cover" />
              <div>
                <div className="font-medium text-slate-900">{give.name}</div>
                {give.category && <Badge variant="outline" className="text-xs mt-1">{give.category}</Badge>}
              </div>
            </div>
          </div>

          {/* Arrow */}
          <div className="hidden sm:flex items-center justify-center">
            <ArrowLeftRight className="h-5 w-5 text-slate-400" />
          </div>

          {/* You Get */}
          <div className="sm:col-span-2">
            <div className="text-xs uppercase tracking-wide text-slate-500 mb-2">{getLabel}</div>
            <div className="flex items-center gap-3">
              <img src={get.image} alt={get.name} className="h-16 w-16 rounded-lg object-cover" />
              <div>
                <div className="font-medium text-slate-900">{get.name}</div>
                {get.category && <Badge variant="outline" className="text-xs mt-1">{get.category}</Badge>}
              </div>
            </div>
          </div>
        </div>

        {(location || actions) && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <div className="text-sm text-slate-600 flex items-center gap-2">
              {location && (
                <>
                  <MapPin className="h-4 w-4" />
                  <span>{location}</span>
                </>
              )}
            </div>
            {actions && <div className="flex items-center gap-2">{actions}</div>}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function SectionTitle({ children }: { children: ReactNode }) {
  return <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-500">{children}</h2>;
}

export default function MatchesPage() {
  const params = useParams<{ userId: string }>();
  const userId = params?.userId ?? "";
  const session = useRequireSession(userId, "matches");

  const [matches, setMatches] = useState<Match[]>([]);
  const [exchanges, setExchanges] = useState<Exchange[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [actionError, setActionError] = useState("");

  const load = useCallback(async () => {
    setLoadError("");
    try {
      const [matchData, exchangeData] = await Promise.all([
        apiService.getMatches(userId),
        apiService.getUserExchanges(userId),
      ]);
      setMatches(matchData.matches);
      setExchanges(exchangeData.exchanges);
    } catch (e) {
      setLoadError(errorMessage(e, "Couldn't load your matches. Is the backend running?"));
    } finally {
      setLoading(false);
    }
  }, [userId]);

  useEffect(() => {
    if (session) load();
  }, [session, load]);

  const runAction = async (id: string, action: () => Promise<unknown>) => {
    setBusyId(id);
    setActionError("");
    try {
      await action();
      await load();
    } catch (e) {
      setActionError(errorMessage(e, "Something went wrong. Please try again."));
    } finally {
      setBusyId(null);
    }
  };

  const proposeSwap = (match: Match) =>
    runAction(match.match_id, () =>
      apiService.createExchange({
        user2_id: match.liked_item.owner.user_id,
        item1_id: match.user_item.id,
        item2_id: match.liked_item.id,
      })
    );

  const setExchangeStatus = (exchange: Exchange, status: ExchangeStatus) =>
    runAction(exchange._id, () =>
      status === "completed"
        ? apiService.completeExchange(exchange._id)
        : apiService.updateExchangeStatus(exchange._id, status)
    );

  if (!session) return null;

  // Matches that already have an open or finished swap aren't "new" anymore
  const swappedPairs = new Set(
    exchanges
      .filter((ex) => ex.status !== "cancelled")
      .flatMap((ex) => [`${ex.item1_id}_${ex.item2_id}`, `${ex.item2_id}_${ex.item1_id}`])
  );
  const newMatches = matches.filter((m) => !swappedPairs.has(`${m.user_item.id}_${m.liked_item.id}`));
  const openSwaps = exchanges.filter((ex) => ex.status === "pending" || ex.status === "confirmed");
  const tradeHistory = exchanges.filter((ex) => ex.status === "completed");

  // View an exchange from the signed-in user's side
  const perspective = (ex: Exchange) => {
    const iAmUser1 = ex.user1_id === userId;
    const mine = iAmUser1 ? ex.item1_details : ex.item2_details;
    const theirs = iAmUser1 ? ex.item2_details : ex.item1_details;
    const partner = iAmUser1 ? ex.user2_details : ex.user1_details;
    return {
      iProposed: iAmUser1,
      give: { name: mine?.title || "Item", image: itemImage(mine?.images), category: mine?.category },
      get: { name: theirs?.title || "Item", image: itemImage(theirs?.images), category: theirs?.category },
      partner: {
        name: partner?.username || "Unknown",
        avatar: assetUrl(partner?.profile?.avatar),
        rating: formatRating(partner?.stats?.rating),
        location: partner?.profile?.location,
      },
      location: theirs?.location,
    };
  };

  const isEmpty = newMatches.length === 0 && openSwaps.length === 0 && tradeHistory.length === 0;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-emerald-50/30">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-white/80 backdrop-blur-sm border-b">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <Link href={`/welcome/${userId}`}>
              <Button variant="ghost" size="sm">
                <ArrowLeft className="h-4 w-4 mr-2" />
                Back
              </Button>
            </Link>
            <h1 className="text-lg font-semibold text-slate-900">My Matches</h1>
            <Link href="/" onClick={clearSession}>
                <Button
                  size="sm"
                  variant="ghost"
                  className="ml-6 px-3 py-1 rounded-full bg-red-400 text-white hover:bg-red-500 hover:text-white"
                >
                  Log Out
                </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="container mx-auto px-4 py-8">
        <div className="max-w-4xl mx-auto space-y-6">
          {actionError && (
            <p className="text-sm text-red-600 text-center" role="alert">{actionError}</p>
          )}

          {loading ? (
            <p className="text-center text-slate-600">Loading matches...</p>
          ) : loadError ? (
            <div className="text-center">
              <p className="text-red-600 mb-6" role="alert">{loadError}</p>
              <Button onClick={load}>Try Again</Button>
            </div>
          ) : isEmpty ? (
            <Card className="text-center border-0 shadow-sm">
              <CardContent className="p-12">
                <h2 className="text-xl font-semibold text-slate-900 mb-2">
                  No trades yet
                </h2>
                <p className="text-slate-600 mb-6">
                  When you and another user like each other’s items, you’ll match here and can propose a swap.
                </p>
                <Link href={`/swipe/${userId}`}>
                  <Button>
                    Start Swiping
                  </Button>
                </Link>
              </CardContent>
            </Card>
          ) : (
            <>
              {/* New mutual matches */}
              {newMatches.length > 0 && (
                <div className="space-y-4">
                  <SectionTitle>New matches</SectionTitle>
                  {newMatches.map((m) => (
                    <TradeCard
                      key={m.match_id}
                      badge={<><Heart className="h-3 w-3" /><span>It’s a match!</span></>}
                      partner={{
                        name: m.liked_item.owner?.username || "Unknown",
                        avatar: assetUrl(m.liked_item.owner?.profile?.avatar),
                        rating: formatRating(m.liked_item.owner?.stats?.rating),
                        location: m.liked_item.owner?.profile?.location,
                      }}
                      giveLabel="You give"
                      give={{ name: m.user_item.title, image: itemImage(m.user_item.images), category: m.user_item.category }}
                      getLabel="You get"
                      get={{ name: m.liked_item.title, image: itemImage(m.liked_item.images), category: m.liked_item.category }}
                      location={m.liked_item.location}
                      actions={
                        <Button
                          size="sm"
                          className="bg-emerald-600 hover:bg-emerald-700"
                          disabled={busyId === m.match_id}
                          onClick={() => proposeSwap(m)}
                        >
                          {busyId === m.match_id ? "Sending..." : "Propose Swap"}
                        </Button>
                      }
                    />
                  ))}
                </div>
              )}

              {/* Swaps in progress */}
              {openSwaps.length > 0 && (
                <div className="space-y-4">
                  <SectionTitle>Swaps in progress</SectionTitle>
                  {openSwaps.map((ex) => {
                    const p = perspective(ex);
                    const busy = busyId === ex._id;
                    let actions: ReactNode;
                    if (ex.status === "pending" && !p.iProposed) {
                      actions = (
                        <>
                          <Button size="sm" variant="outline" disabled={busy} onClick={() => setExchangeStatus(ex, "cancelled")}>
                            Decline
                          </Button>
                          <Button size="sm" className="bg-emerald-600 hover:bg-emerald-700" disabled={busy} onClick={() => setExchangeStatus(ex, "confirmed")}>
                            Accept
                          </Button>
                        </>
                      );
                    } else if (ex.status === "pending") {
                      actions = (
                        <>
                          <span className="text-sm text-slate-500">Waiting for {p.partner.name}</span>
                          <Button size="sm" variant="outline" disabled={busy} onClick={() => setExchangeStatus(ex, "cancelled")}>
                            Cancel
                          </Button>
                        </>
                      );
                    } else {
                      actions = (
                        <>
                          <Button size="sm" variant="outline" disabled={busy} onClick={() => setExchangeStatus(ex, "cancelled")}>
                            Cancel
                          </Button>
                          <Button size="sm" className="bg-emerald-600 hover:bg-emerald-700" disabled={busy} onClick={() => setExchangeStatus(ex, "completed")}>
                            Mark as Swapped
                          </Button>
                        </>
                      );
                    }
                    return (
                      <TradeCard
                        key={ex._id}
                        badge={<span>{ex.status === "pending" ? (p.iProposed ? "Swap proposed" : "Swap request") : "Swap accepted"}</span>}
                        partner={p.partner}
                        giveLabel="You give"
                        give={p.give}
                        getLabel="You get"
                        get={p.get}
                        location={p.location}
                        actions={actions}
                      />
                    );
                  })}
                </div>
              )}

              {/* Completed swaps */}
              {tradeHistory.length > 0 && (
                <div className="space-y-4">
                  <SectionTitle>Trade history</SectionTitle>
                  {tradeHistory.map((ex) => {
                    const p = perspective(ex);
                    return (
                      <TradeCard
                        key={ex._id}
                        badge={
                          <>
                            <CalendarDays className="h-3 w-3" />
                            <span>{new Date(ex.completion_date || ex.updated_at).toLocaleDateString()}</span>
                          </>
                        }
                        partner={p.partner}
                        giveLabel="You gave"
                        give={p.give}
                        getLabel="You got"
                        get={p.get}
                        location={p.location}
                      />
                    );
                  })}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
