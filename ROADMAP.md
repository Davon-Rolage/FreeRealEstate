# FreeRealEstate - Project Roadmap

### Project-specific tasks
- [ ] SEO optimization
- [ ] Add functionality for recommended listings
- [x] On the listing create page, sort availability dropdown by ID
- [x] Implement dependency scanning
- [x] Test Mobile Google OAuth
- [x] Test mobile app in production, identify poor practices and fix them, write some instructions how to run the app in dev and push to prod
- [x] Add footer icons for facebook, instagram, line, tiktok
- [x] (bug) Change password functionality has a modal and a separate page
- [x] Implement django-allauth for email sending (account creation, password)
- [x] Implement Google OAuth for sign up/in. 
- [x] Strictly follow CSP policy

### Quick Wins & Bug Fixes
- [ ] Add a relevant icon to the mobile app

### Security and Performance
Block obvious junk at the edge (optional), Nginx:
- [x] Block requests containing certain keywords
- [ ] Rate-limit unknown paths

### Image Optimization
For even better performance, consider:
- [ ] WebP format support (smaller than JPEG with same quality)
- [ ] Client-side thumbnail generation during upload
- [ ] CDN integration for image delivery
- [ ] Implementing image placeholders (blur-up technique)

### Redis & Celery
- [ ] API endpoints for agents
- [ ] Featured property rotation, data cleanup (remove old sessions, expired tokens, unused images)
- [ ] Caching with Redis: property listings cache, user session storage, API response caching, template fragment caching, database query caching
- [ ] Real time features: live notifications, online status, view counters, message queues
- [ ] Form submission limits
- [ ] Search throttling
- [x] Login attempt tracking
- [ ] cAPI rate limiting
- [x] Mobile app development (React Native)
- [ ] Appointment scheduling system
- [ ] Optimize database queries for large datasets
- [x] Implement Redis caching

### Phase 1 - Core Enhancements (Next 1-2 months)
- [ ] Add commission rate validation (0-100%)
- [x] Implement property comparison feature
- [ ] Add mortgage calculator
- [x] Implement advanced search filters

### Phase 2 - User Experience (Next 2-4 months)
- [ ] Virtual tour integration (360° images)
- [x] Real-time notifications system
- [ ] Enhanced messaging with file attachments

### Phase 3 - Business Features (Next 4-6 months)
- [ ] Market analytics dashboard
- [ ] MLS system integration
- [ ] AI-powered property recommendations
- [ ] Document management system
- [ ] Blockchain smart contracts

### Phase 4 - Advanced Features (Future)
- [ ] Multi-language support expansion
- [ ] International property listings
- [ ] Investment property analysis tools
- [ ] Property management software integration
- [ ] CRM system for agents

## Technical Improvements Needed
- [ ] Add comprehensive test coverage
- [ ] Set up CI/CD pipeline
- [ ] Enhance security with 2FA

## Marketing & Growth Ideas
- [ ] SEO optimization for property pages
- [ ] Social media integration
- [ ] Email marketing campaigns
- [ ] Referral program implementation
- [ ] Partnership with real estate agencies

## Notes & Ideas
*Add your brainstorming and random ideas here*
- [ ] Add Sentry for Error Tracking (explore the package first)

### Fixed and Implemented
- [x] Fix buggy navbar on the mobile view version of the website
- [x] Fix mobile app fetching data from ngrok url
- [x] Fix bug with slug. Now, if a created property has a space in the slug, the listing won't create
- [x] On the listing create and edit pages, when uploading images, use celery to upload the image to db and serve to the user an optimized image with `django-imagekit` 
- [x] Add watermark to uploaded listing images
- [x] Mobile app development (React Native)
- [x] Add ordering to property features
- [x] Add feature for users to block other users and not receive messages from them
- [x] Finish internationalization
- [x] On the create listing page, fix boolean fields not being selected upon clicking
- [x] Implement registering as an agent and becoming an agent from user
- [x] Add functionality for saved searches
- [x] In prod, when creating a listing, when uploading images, it takes long time and there is an error adding image, but it is saved after all despite the error, debug
- [x] Fix the `minimum_lease_months` search field in the /search/ page
- [x] Add `minimum_lease_months` field to the property model
- [x] Limit No. of unsuccessful login attempts to 15, then block for 24 hours
- [x] Make filter sidebar wider upon clicking
- [x] Put limit to the number of property images
- [x] Fix sockets in mobile messaging app
- [x] Fix messaging layout for mobile version
- [x] Remove experience field from agents
- [x] Finish cleanup_expired_tokens celery beat task
- [x] On `listings` and `favorites` page, on mobile view fix the layout issue
- [x] Fix optimizing images with celery command `python manage.py run_maintenance --task images`
- [x] On listing create page, restyle layout (incl. property features page)
- [x] Add celery task to backup database and run it daily
- [x] On the listing detail page, show `minimum_lease_months` field and restyle
- [x] On the property list page, fix the badge colors ("sold" gray color on list page, but red color in detail page)
- [x] Add user search button on `compose` page for mobile experience
- [x] Fix and style index page
- [x] Revise user dashboard content
- [x] Fix styling of property compare page
- [x] On compare page, in the URL fields, there are listings ID shown, not secure
- [x] Fix showing and adding `property_features` to listings
- [x] Create a changelog (or release notes) including date of implementation accessible from the navbar to staff in nice style. 
- [x] Implement db extension in PyCharm
- [x] In production, replace `gunicorn` for `daphne` for messaging websockets
- [x] Add tests (unittests, integration tests for API endpoints, websocket tests for messaging)
- [x] Fix avatars not displaying properly
- [x] On the favorites page, refactor "Export to CSV" functionality
- [x] On property details page, the admin avatar is wrong
- [x] On the profile page, add more notifications options
- [x] Backup generation, sitemap generation
- [x] Email & Notifications: welcome emails, email verification, password reset emails
- [x] Property inquiry notifications.
- [x] Image optimization, property indexing, view count tracking
- [x] Add Docker for production
- [x] Embed Redis for caching and Celery for background tasks
- [x] Add Docker for development
- [x] Upon hovering on a language in the navbar's profile dropdown menu, it blends in with the background, just don't change the language's text color
- [x] Add option to delete messages or conversations (one way or both). Right-click on the message and select delete. When deleting a message, show a confirmation modal with an option to delete it for both users or just for me
- [x] Pin conversation to top of the list
- [x] On navbar, when I select a language, on hover it blends in with bg
- [x] On the agents list page, on the bottom, there's a not working button "Become an Agent"
- [x] Add {% trans ' ' %} tag to "/mo" for property rental price
- [x] When I favorite a listing, it shows an icon "adding", shows a toast that it's successful, but the icon doesn't change to favorited unless I refresh a page
- [x] On the favorites page, fix and add 'Add Notes' functionality to all view layouts, with confirmation modal on removal
- [x] On the messages page, add icon to send a message, and center align the circle icon, now it's aligned to the bottom
- [x] On the profile page, add option to disable pop up messages for new messages
- [x] New message toast alert does not pop up
- [x] Optimize database queries for large datasets (messaging, list of agents)
- [x] Add `django-debug-toolbar` (dev only)
- [x] XSS Vulnerability in Chat | thread.html:620 | This directly injects content into HTML. Use proper escaping or textContent.
- [x] In messaging app, make a socket connection to notify when a new message is sent, and get new messages without refreshing the page
- [x] Style Index page
- [x] Superuser is shown in the list of agents, not show them
- [x] Remove the property reviews functionality
- [x] In the property details page, fix the "No. views" stats to only show the number of unique visitors who viewed this property
- [x] Finish customizing listing card style (what is included, what not)
- [x] Finish the change avatar functionality (fix updating avatar if I'm not this user)
- [x] Test deactivate/delete account
- [x] Forgot password functionality
- [x] Reset password functionality
- [x] Fix styling on the register page
- [x] Register functionality
- [x] Add favicon and logo
- [x] Fix carousel background style (make it fade away, for "next" arrow)
- [x] Add carousel for listing images both on preview and on the detail page
- [x] Change <pk> in the URL to either slugs for listings, or username for users
- [x] Unify and join filter and layout forms to follow DRY
- [x] Upon clicking on the property image, redirect to the property detail page
- [x] On the advanced search page, put the filter options more to the left
- [x] On the messages, redirect to the user profile (or agent page) upon clicking on the avatar
- [x] Unify price text coloring to have one
- [x] Put styling in CSS files to follow DRY
- [x] Add icons to agents
- [x] On the advanced search page, fix layout (esp. table layout)
- [x] On the favorites page, if I click "Grid view" it glitches, fix
- [x] On the listing details, refactor the "Add notes" field
- [x] On image hovering, show favorites and share buttons
- [x] When "Writing to Agent", check if already have conversation with this agent, and redirect to it if so, otherwise just create a new conversation

---
*Last updated: December 2025*
