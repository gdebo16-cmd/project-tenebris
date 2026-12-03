import { Outlet } from 'react-router';
import Sidebar from './Sidebar';
import AppBar from './AppBar';

// Every logged-in page: the top bar (AppBar: which kind depends on the page), the site menu, then the page itself
export default function AppLayout() {
    return (
        <>
            <AppBar />
            <Sidebar />
            <Outlet />
        </>
    );
}