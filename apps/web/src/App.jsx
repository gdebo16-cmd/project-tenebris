import { lazy, Suspense } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router';
import RequireLogin from './components/layout/RequireLogin';
import CharacterSheetPage from './features/sheets/CharacterSheetPage.tsx';
import MonsterSheetPage from './features/sheets/MonsterSheetPage.tsx';
import DmPage from './features/dm/DmPage.tsx';
import PlayPage from './features/play/PlayPage.tsx';
import LoginPage from './features/auth/LoginPage';
import RegisterPage from './features/auth/RegisterPage';
import HomePage from './features/home/HomePage';
import InventoryPage from './features/inventory/InventoryPage';
import CharacterForm from './features/character-form/CharacterForm.tsx';
import usePageTheme from './hooks/usePageTheme';
import CampaignPage from './features/campaign/CampaignPage';
import CreateCampaign from './features/campaign/CreateCampaign';
import CampaignList from './features/campaign/CampaignList';
import JoinCampaign from './features/campaign/JoinCampaign';
import CharactersPage from './features/characters/CharactersPage';
import AppLayout from './components/layout/AppLayout';
import Loader from './components/ui/Loader.jsx';


// The table brings in three.js (big), so it's only downloaded when someone opens the table
const TablePage = lazy(() => import('./features/table/pages/TablePage.tsx'));
const MapEditorPage = lazy(() => import('./features/table/pages/MapEditorPage.tsx'));
const DiceLab = lazy(() => import('./features/dice/DiceLab.tsx'));
// the three reference books (in the site menu) are only downloaded when someone opens one
const HandbookPage = lazy(() => import('./features/books/HandbookPage.tsx'));
const MonsterManualPage = lazy(() => import('./features/books/MonsterManualPage.tsx'));
const CompendiumPage = lazy(() => import('./features/books/CompendiumPage.tsx'));

function ThemeWatcher() {
    usePageTheme();
    return null;
}

function App() {
    return (
        <BrowserRouter>
            {/* the game content pack is loaded once someone is logged in: RequireLogin.jsx */}
            <ThemeWatcher />
            <Routes>
                <Route path="/" element={<Navigate to="/login" replace />} />
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
                <Route element={<RequireLogin />}>
                    {/* step 20: the phone remote fills the whole phone screen, without the app's menus */}
                    <Route path="/campaign/:campId/play" element={<PlayPage />} />
                    {/* turn economy E5: the DM window opens in a window of its own, without the app's sidebar */}
                    <Route element={<AppLayout />}>
                        <Route path="/home" element={<HomePage />} />
                        <Route path="/campaign/:campId" element={<CampaignPage />} />
                        <Route path="/campaign/:campId/dm" element={<DmPage />} />
                        <Route path="/campaign/:campId/table" element={<Suspense fallback={<Loader />}><TablePage /></Suspense>} />
                        <Route path="/campaign/:campId/maps" element={<Suspense fallback={<Loader />}><MapEditorPage /></Suspense>} />
                        <Route path="/campaign/:campId/maps/:sceneId" element={<Suspense fallback={<Loader />}><MapEditorPage /></Suspense>} />
                        <Route path="/campaign/:campId/dice" element={<Suspense fallback={<Loader />}><DiceLab /></Suspense>} />
                        <Route path="/monsters/:id" element={<MonsterSheetPage />} />
                        <Route path="/campaign_list" element={<CampaignList />} />
                        <Route path="/join/:code" element={<JoinCampaign />} />
                        <Route path="/create_campaign" element={<CreateCampaign />} />
                        <Route path="/characters" element={<CharactersPage />} />
                        <Route path="/characters/new" element={<CharacterForm />} />
                        <Route path="/characters/:id" element={<CharacterSheetPage />} />
                        <Route path="/characters/:id/inventory" element={<InventoryPage />} />
                        <Route path="/characters/:id/edit" element={<CharacterForm />} />
                        {/* the reference books: contents, and one entry */}
                        <Route path="/books/handbook" element={<Suspense fallback={<Loader />}><HandbookPage /></Suspense>} />
                        <Route path="/books/handbook/:chapter" element={<Suspense fallback={<Loader />}><HandbookPage /></Suspense>} />
                        <Route path="/books/handbook/:chapter/:entry" element={<Suspense fallback={<Loader />}><HandbookPage /></Suspense>} />
                        <Route path="/books/monsters" element={<Suspense fallback={<Loader />}><MonsterManualPage /></Suspense>} />
                        <Route path="/books/monsters/:id" element={<Suspense fallback={<Loader />}><MonsterManualPage /></Suspense>} />
                        <Route path="/books/compendium" element={<Suspense fallback={<Loader />}><CompendiumPage /></Suspense>} />
                        <Route path="/books/compendium/:chapter" element={<Suspense fallback={<Loader />}><CompendiumPage /></Suspense>} />
                    </Route>
                </Route>
                <Route path="*" element={<p>Page not found. <a href="/home">Go home</a></p>} />
            </Routes>
        </BrowserRouter>
    );
}

export default App;
