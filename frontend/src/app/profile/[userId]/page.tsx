"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Avatar } from "@/components/ui/avatar";
import {
  ArrowLeft,
  Camera,
  MapPin,
  Star,
  Edit3,
  Plus,
  Trash2,
  X
} from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import apiService, { assetUrl, errorMessage, itemImage, type Item, type User } from "@/lib/api";
import { clearSession, useRequireSession } from "@/lib/session";
import { formatRating, joinedFromId } from "@/lib/format";

type ItemStatusLabel = "Available" | "Pending" | "Swapped";

interface ProfileItem {
  id: string;
  name: string;
  description: string;
  image: string;
  category: string;
  status: ItemStatusLabel;
}

interface ProfileForm {
  name: string;
  bio: string;
  location: string;
  avatar: string;
}

function toProfileForm(user: User): ProfileForm {
  return {
    name: user.username,
    bio: user.profile?.bio || "",
    location: user.profile?.location || "",
    avatar: user.profile?.avatar || "",
  };
}

export default function ProfilePage() {
  const params = useParams<{ userId: string }>();
  const userId = params?.userId ?? "";
  const session = useRequireSession(userId, "profile");

  const [user, setUser] = useState<User | null>(null);
  const [loadError, setLoadError] = useState("");
  const [isEditing, setIsEditing] = useState(false);
  const [profile, setProfile] = useState<ProfileForm>({ name: "", bio: "", location: "", avatar: "" });
  const [saving, setSaving] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const avatarInputRef = useRef<HTMLInputElement>(null);

  const [myItems, setMyItems] = useState<ProfileItem[]>([]);

  // Add Item modal state
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [newItem, setNewItem] = useState({
    name: "",
    description: "",
    category: "",
    condition: "Excellent",
    location: "",
    photoFile: null as File | null,
    photoPreview: "" as string
  });
  const [addingItem, setAddingItem] = useState(false);
  const [addItemError, setAddItemError] = useState("");

  const categoryOptions = useMemo(
    () => [
      "Electronics",
      "Fashion",
      "Kitchen",
      "Books",
      "Plants",
      "Home",
      "Toys",
      "Other"
    ],
    []
  );

  const conditionOptions = ["Excellent", "Good", "Fair"] as const;

  const loadProfile = useCallback(async () => {
    setLoadError("");
    try {
      const [userData, itemsData, exchangesData] = await Promise.all([
        apiService.getUser(userId),
        apiService.getUserItems(userId),
        apiService.getUserExchanges(userId),
      ]);
      setUser(userData);
      setProfile(toProfileForm(userData));

      // Items in an exchange that hasn't finished yet show as "Pending"
      const pendingItemIds = new Set(
        exchangesData.exchanges
          .filter((ex) => ex.status === "pending" || ex.status === "confirmed")
          .flatMap((ex) => [ex.item1_id, ex.item2_id])
      );
      setMyItems(
        itemsData.items
          .filter((item: Item) => item.status !== "removed")
          .map((item: Item) => ({
            id: item._id,
            name: item.title,
            description: item.description,
            image: itemImage(item.images),
            category: item.category,
            status:
              item.status === "exchanged" ? "Swapped" : pendingItemIds.has(item._id) ? "Pending" : "Available",
          }))
      );
    } catch (e) {
      setLoadError(errorMessage(e, "Couldn't load your profile. Is the backend running?"));
    }
  }, [userId]);

  useEffect(() => {
    if (session) loadProfile();
  }, [session, loadProfile]);

  const resetNewItem = () => {
    if (newItem.photoPreview) URL.revokeObjectURL(newItem.photoPreview);
    setNewItem({
      name: "",
      description: "",
      category: "",
      condition: "Excellent",
      location: profile.location,
      photoFile: null,
      photoPreview: ""
    });
    setAddItemError("");
  };

  const openAddModal = () => {
    resetNewItem();
    setIsAddModalOpen(true);
  };

  const handleAddItemSubmit = async () => {
    if (!newItem.name.trim() || !newItem.description.trim() || !newItem.location.trim()) return;
    setAddingItem(true);
    setAddItemError("");
    try {
      const images: string[] = [];
      if (newItem.photoFile) {
        const upload = await apiService.uploadImage(newItem.photoFile);
        images.push(upload.image_url);
      }
      await apiService.createItem({
        title: newItem.name.trim(),
        description: newItem.description.trim(),
        category: newItem.category || "Other",
        condition: newItem.condition,
        location: newItem.location.trim(),
        images,
      });
      setIsAddModalOpen(false);
      resetNewItem();
      await loadProfile();
    } catch (e) {
      setAddItemError(errorMessage(e, "Couldn't add the item. Please try again."));
    } finally {
      setAddingItem(false);
    }
  };

  const handleDeleteItem = async (item: ProfileItem) => {
    if (!window.confirm(`Remove "${item.name}" from your listings?`)) return;
    try {
      await apiService.updateItemStatus(item.id, "removed");
      setMyItems((items) => items.filter((i) => i.id !== item.id));
    } catch (e) {
      window.alert(errorMessage(e, "Couldn't remove the item."));
    }
  };

  const handleAvatarChange = async (file: File | undefined) => {
    if (!file) return;
    setUploadingAvatar(true);
    setProfileError("");
    try {
      const upload = await apiService.uploadImage(file);
      setProfile((p) => ({ ...p, avatar: upload.image_url }));
    } catch (e) {
      setProfileError(errorMessage(e, "Couldn't upload the photo."));
    } finally {
      setUploadingAvatar(false);
      if (avatarInputRef.current) avatarInputRef.current.value = "";
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setProfileError("");
    try {
      await apiService.updateProfile(userId, {
        bio: profile.bio,
        location: profile.location,
        avatar: profile.avatar,
      });
      setUser((u) => (u ? { ...u, profile: { bio: profile.bio, location: profile.location, avatar: profile.avatar } } : u));
      setIsEditing(false);
    } catch (e) {
      setProfileError(errorMessage(e, "Couldn't save your profile."));
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    if (user) setProfile(toProfileForm(user));
    setProfileError("");
    setIsEditing(false);
  };

  if (!session) return null;

  if (!user) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-50 to-emerald-50/30">
        <div className="container mx-auto px-4 py-16 text-center">
          {loadError ? (
            <>
              <p className="text-red-600 mb-6" role="alert">{loadError}</p>
              <Button onClick={loadProfile}>Try Again</Button>
            </>
          ) : (
            <p className="text-slate-600">Loading profile...</p>
          )}
        </div>
      </div>
    );
  }

  const rating = formatRating(user.stats?.rating);
  const swaps = user.stats?.items_exchanged ?? 0;
  const joined = joinedFromId(user.user_id);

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
            <h1 className="text-lg font-semibold text-slate-900">My Profile</h1>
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

      <div className="container mx-auto px-4 py-8">
        <div className="max-w-4xl mx-auto space-y-8">
          {/* Profile Header */}
          <Card className="border-0 shadow-sm">
            <CardContent className="p-8">

            <div className="right-0 flex justify-end mb-4">
              <Button
              variant="ghost"
              size="sm"
              onClick={() => (isEditing ? handleCancel() : setIsEditing(true))}
            >
              <Edit3 className="h-4 w-4 right" />
              </Button>
            </div>

              <div className="flex flex-col md:flex-row gap-8 items-start">
                <div className="relative">
                  <Avatar
                    src={assetUrl(profile.avatar)}
                    alt={profile.name}
                    fallback={profile.name.charAt(0).toUpperCase()}
                    className="h-24 w-24"
                  />
                  {isEditing && (
                    <>
                      <Button
                        size="sm"
                        className="absolute -bottom-2 -right-2 rounded-full h-8 w-8"
                        onClick={() => avatarInputRef.current?.click()}
                        disabled={uploadingAvatar}
                      >
                        <Camera className="h-4 w-4" />
                      </Button>
                      <input
                        ref={avatarInputRef}
                        type="file"
                        accept="image/*"
                        className="hidden"
                        onChange={(e) => handleAvatarChange(e.target.files?.[0])}
                      />
                    </>
                  )}
                </div>

                <div className="flex-1 space-y-4">
                  {isEditing ? (
                    <div className="space-y-4">
                      <div>
                        <Label htmlFor="name">Name</Label>
                        <Input
                          id="name"
                          value={profile.name}
                          disabled
                          title="Your username can't be changed"
                          className="mt-1"
                        />
                      </div>
                      <div>
                        <Label htmlFor="bio">Bio</Label>
                        <Textarea
                          id="bio"
                          value={profile.bio}
                          onChange={(e) => setProfile({...profile, bio: e.target.value})}
                          className="mt-1"
                          rows={3}
                        />
                      </div>
                      <div>
                        <Label htmlFor="location">Location</Label>
                        <Input
                          id="location"
                          value={profile.location}
                          onChange={(e) => setProfile({...profile, location: e.target.value})}
                          className="mt-1"
                        />
                      </div>
                      {profileError && (
                        <p className="text-sm text-red-600" role="alert">{profileError}</p>
                      )}
                      <div className="flex gap-3">
                        <Button onClick={handleSave} disabled={saving || uploadingAvatar}>
                          {saving ? "Saving..." : "Save Changes"}
                        </Button>
                        <Button variant="outline" onClick={handleCancel}>
                          Cancel
                        </Button>
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      <div>
                        <h1 className="text-2xl font-bold text-slate-900">
                          {profile.name}
                        </h1>
                        {profile.location && (
                          <div className="flex items-center gap-2 text-slate-600">
                            <MapPin className="h-4 w-4" />
                            <span>{profile.location}</span>
                          </div>
                        )}
                      </div>
                      <p className="text-slate-600 leading-relaxed">
                        {profile.bio || "No bio yet. Click the pencil to add one."}
                      </p>
                      <div className="flex items-center gap-6">
                        <div className="flex items-center gap-2">
                          <Star className="h-4 w-4 text-yellow-500 fill-current" />
                          <span className="text-sm font-medium">{rating}</span>
                        </div>
                        <div className="text-sm text-slate-600">
                          {swaps} swaps
                        </div>
                        {joined && (
                          <div className="text-sm text-slate-600">
                            Joined {joined}
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* My Items */}
          <Card className="border-0 shadow-sm">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle>My Items</CardTitle>
                  <CardDescription>
                    Items you&apos;ve listed for swapping
                  </CardDescription>
                </div>
                <Button size="sm" onClick={openAddModal}>
                  <Plus className="h-4 w-4 mr-2" />
                  Add Item
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {myItems.length === 0 && (
                <p className="text-sm text-slate-600">You haven&apos;t listed any items yet.</p>
              )}
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                {myItems.map((item) => (
                  <Card key={item.id} className="overflow-hidden">
                    <div className="relative">
                      <img
                        src={item.image}
                        alt={item.name}
                        className="w-full h-48 object-cover"
                      />
                      <div className="absolute top-2 left-2">
                        <Badge
                          variant={item.status === 'Available' ? 'default' :
                                  item.status === 'Pending' ? 'secondary' : 'outline'}
                        >
                          {item.status}
                        </Badge>
                      </div>
                      {item.status === 'Available' && (
                        <div className="absolute top-2 right-2">
                          <Button
                            size="sm"
                            variant="ghost"
                            className="h-8 w-8 p-0 bg-white/80 hover:bg-white"
                            onClick={() => handleDeleteItem(item)}
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      )}
                    </div>
                    <CardContent className="p-4">
                      <h3 className="font-semibold text-slate-900 mb-1">
                        {item.name}
                      </h3>
                      <p className="text-sm text-slate-600 mb-2">
                        {item.description}
                      </p>
                      <Badge variant="outline" className="text-xs">
                        {item.category}
                      </Badge>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Stats */}
          <div className="grid md:grid-cols-3 gap-6">
            <Card className="text-center border-0 shadow-sm">
              <CardContent className="p-6">
                <div className="text-2xl font-bold text-emerald-600 mb-2">{swaps}</div>
                <div className="text-sm text-slate-600">Items Swapped</div>
              </CardContent>
            </Card>
            <Card className="text-center border-0 shadow-sm">
              <CardContent className="p-6">
                <div className="text-2xl font-bold text-emerald-600 mb-2">{rating}</div>
                <div className="text-sm text-slate-600">Average Rating</div>
              </CardContent>
            </Card>
            <Card className="text-center border-0 shadow-sm">
              <CardContent className="p-6">
                <div className="text-2xl font-bold text-emerald-600 mb-2">{myItems.length}</div>
                <div className="text-sm text-slate-600">Items Listed</div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>

      {/* Add Item Modal */}
      {isAddModalOpen && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center">
          <div className="absolute inset-0 bg-black/50" onClick={() => { setIsAddModalOpen(false); resetNewItem(); }} />
          <div className="relative z-[61] w-full max-w-lg mx-4">
            <div className="bg-white rounded-xl shadow-2xl border">
              <div className="flex items-center justify-between px-6 py-4 border-b">
                <h3 className="text-lg font-semibold text-slate-900">Add New Item</h3>
                <Button variant="ghost" size="icon" onClick={() => { setIsAddModalOpen(false); resetNewItem(); }} className="h-9 w-9">
                  <X className="h-4 w-4" />
                </Button>
              </div>
              <div className="p-6 space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="item-name">Item Name</Label>
                  <Input
                    id="item-name"
                    placeholder="e.g., Vintage Camera"
                    value={newItem.name}
                    onChange={(e) => setNewItem({ ...newItem, name: e.target.value })}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="item-description">Description</Label>
                  <Textarea
                    id="item-description"
                    rows={4}
                    placeholder="Describe the item's condition, brand, size, and any details buyers should know."
                    value={newItem.description}
                    onChange={(e) => setNewItem({ ...newItem, description: e.target.value })}
                  />
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="item-condition">Condition</Label>
                    <select
                      id="item-condition"
                      className="w-full h-10 border rounded-md px-3 text-sm bg-white"
                      value={newItem.condition}
                      onChange={(e) => setNewItem({ ...newItem, condition: e.target.value })}
                    >
                      {conditionOptions.map(opt => (
                        <option key={opt} value={opt}>{opt}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="item-category">Category</Label>
                    <select
                      id="item-category"
                      className="w-full h-10 border rounded-md px-3 text-sm bg-white"
                      value={newItem.category}
                      onChange={(e) => setNewItem({ ...newItem, category: e.target.value })}
                    >
                      <option value="" disabled>Select a category</option>
                      {categoryOptions.map(opt => (
                        <option key={opt} value={opt}>{opt}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="item-location">Location</Label>
                  <Input
                    id="item-location"
                    placeholder="e.g., San Francisco, CA"
                    value={newItem.location}
                    onChange={(e) => setNewItem({ ...newItem, location: e.target.value })}
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="item-photo">Item Photo</Label>
                  <div className="flex items-center gap-4">
                    <Input
                      id="item-photo"
                      type="file"
                      accept="image/*"
                      onChange={(e) => {
                        const file = e.target.files?.[0] || null;
                        if (!file) {
                          if (newItem.photoPreview) URL.revokeObjectURL(newItem.photoPreview);
                          setNewItem({ ...newItem, photoFile: null, photoPreview: "" });
                          return;
                        }
                        const preview = URL.createObjectURL(file);
                        if (newItem.photoPreview) URL.revokeObjectURL(newItem.photoPreview);
                        setNewItem({ ...newItem, photoFile: file, photoPreview: preview });
                      }}
                    />
                    {newItem.photoPreview && (
                      <img src={newItem.photoPreview} alt="Preview" className="h-16 w-16 object-cover rounded-md border" />
                    )}
                  </div>
                </div>

                {addItemError && (
                  <p className="text-sm text-red-600" role="alert">{addItemError}</p>
                )}
              </div>
              <div className="flex items-center justify-end gap-3 px-6 py-4 border-t">
                <Button variant="outline" onClick={() => { setIsAddModalOpen(false); resetNewItem(); }}>
                  Cancel
                </Button>
                <Button
                  onClick={handleAddItemSubmit}
                  disabled={addingItem || !newItem.name.trim() || !newItem.description.trim() || !newItem.location.trim()}
                  className="bg-emerald-600 hover:bg-emerald-700"
                >
                  {addingItem ? "Adding..." : "Add Item"}
                </Button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
