import { Navigate, Route, Routes } from "react-router-dom";
import AppShell from "@/components/AppShell";
import AssistantPage from "@/pages/AssistantPage";
import IngredientsPage from "@/pages/IngredientsPage";
import MembersPage from "@/pages/MembersPage";
import MenuPage from "@/pages/MenuPage";
import PickPage from "@/pages/PickPage";
import PlansPage from "@/pages/PlansPage";
import RecipesPage from "@/pages/RecipesPage";
import SettingsPage from "@/pages/SettingsPage";
import ShoppingPage from "@/pages/ShoppingPage";

export default function App({ onSignOut, signingOut }: { onSignOut?: () => void; signingOut?: boolean }) {
  return (
    <Routes>
      <Route element={<AppShell onSignOut={onSignOut} signingOut={signingOut} />}>
        <Route index element={<Navigate to="/pick" replace />} />
        <Route path="/menu" element={<MenuPage />} />
        <Route path="/recipes" element={<RecipesPage />} />
        <Route path="/pick" element={<PickPage />} />
        <Route path="/shopping" element={<ShoppingPage />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/plans" element={<PlansPage />} />
        <Route path="/ingredients" element={<IngredientsPage />} />
        <Route path="/members" element={<MembersPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/pick" replace />} />
      </Route>
    </Routes>
  );
}
